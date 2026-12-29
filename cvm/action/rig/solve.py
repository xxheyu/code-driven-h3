"""3-D performance controls. Coordinates are centimetres, +X right, +Y up, +Z camera side."""

from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

from .orient import empty_palm, prepare_support, transport
from .shapes import profiles


@lru_cache(None)
def sole():
    return np.array(profiles()["shoe"][0])


def keys(t, points):
    """Sample a continuous track only within one camera cut."""
    points = np.asarray(points, dtype=float)
    if points.ndim == 1:
        return np.tile(points, (len(t), 1))
    if len(points) == 1:
        return keys(t, points[0, 1:])
    times = points[:, 0]
    return PchipInterpolator(times, points[:, 1:])(np.clip(t, times[0], times[-1]))


def length(v):
    return np.linalg.norm(v, axis=-1, keepdims=True)


def unit(v):
    return v / np.maximum(length(v), 1e-10)


def perpendicular(axis, pole):
    projected = pole - (pole * axis).sum(-1, keepdims=True) * axis
    backup = np.eye(3)[np.argmin(abs(axis), axis=-1)]
    return unit(np.where(length(projected) < 1e-5, np.cross(axis, backup), projected))


def along(direction, front):
    """Orient the Y axis along a bone, Z pointing toward its anterior side."""
    y = unit(direction)
    z = perpendicular(y, front)
    return np.stack([np.cross(y, z), y, z], axis=-1)


def rot(order, *args):
    angles = np.stack(np.broadcast_arrays(*args), axis=-1)
    if len(order) == 1:
        angles = angles[..., 0]
    return Rotation.from_euler(order, angles, degrees=True).as_matrix()


def mv(m, v):
    return (m @ np.asarray(v)[..., None])[..., 0]


def stabilize(centre, axis, normal, bend):
    """Suppress pole flips near a folded elbow/knee without retiming a contact.

    A two-link solution may rotate around the ray from joint to effector.
    Solve only that angle in unstable intervals within this shot. Keeping the
    same radius and axis preserves the end position and both bone lengths.
    """
    reference = centre + normal * bend
    if len(reference) < 3:
        return normal
    jumps = np.flatnonzero(length(np.diff(reference, axis=0))[:, 0] > 24)
    if not len(jumps):
        return normal
    movable = np.unique(np.clip((jumps[:, None] + np.arange(-2, 4)).ravel(), 0, len(reference) - 1))
    tangent = np.cross(axis, normal)

    def score(theta):
        angle = np.zeros((len(reference), 1))
        angle[movable, 0] = theta
        c, s = np.cos(angle), np.sin(angle)
        position = centre + bend * (normal * c + tangent * s)
        velocity = np.diff(position, axis=0)
        acceleration = np.diff(velocity, axis=0)
        deviation = position - reference
        loss = (deviation**2).sum() + 0.65 * (velocity**2).sum() + 0.75 * (acceleration**2).sum()
        grad = deviation.copy()
        grad[:-1] -= 0.65 * velocity
        grad[1:] += 0.65 * velocity
        grad[:-2] += 0.75 * acceleration
        grad[1:-1] -= 1.5 * acceleration
        grad[2:] += 0.75 * acceleration
        derivative = 2 * (grad * bend * (tangent * c - normal * s)).sum(1)
        return loss, derivative[movable]

    fit = minimize(score, np.zeros(len(movable)), method="L-BFGS-B", jac=True, options={"maxiter": 45})
    angle = fit.x[:, None]
    result = normal.copy()
    result[movable] = normal[movable] * np.cos(angle) + tangent[movable] * np.sin(angle)
    return result


def solve_limb(base, target, pole, a, b):
    """Two rigid links bending toward a supplied elbow or knee pole."""
    reach = target - base
    axis = unit(reach)
    normal = perpendicular(axis, pole)
    d = np.clip(length(reach), abs(a - b) + 0.5, a + b - 0.04)
    x = (d * d + a * a - b * b) / (2 * d)
    bend = np.sqrt(np.maximum(a * a - x * x, 0))
    normal = stabilize(base + axis * x, axis, normal, bend)
    return base + axis * x + normal * bend, base + axis * d, normal


def camera(t, track):
    """Look-at point XYZ, height at that depth, azimuth, elevation, distance, optional roll."""
    p = keys(t, track)
    h, az, el, d = p[:, 3:7].T
    basis = rot("YXZ", az, -el, p[:, 7] if p.shape[1] > 7 else 0.0)
    eye = p[:, :3] + basis[:, :, 2] * d[:, None]
    return eye, basis, h / d


def project(view, points, height=512):
    eye, basis, span = view
    pos = mv(basis.transpose(0, 2, 1), points - eye)
    xy = pos[:, :2] / (-pos[:, 2:] * span[:, None])
    return height * (xy * [1, -1] + [0.875, 0.5])


def _pair(t, track):
    points = keys(t, track)
    if points.shape[1] != 6:
        raise ValueError("Expected two XYZ triples")
    return np.split(points, 2, axis=1)


def _footwork(t, hip, pelvis, hipyaw, feet, toes, lock):
    """Lower the hips enough for a planted foot to meet its target."""
    if toes is None:
        foot_axes = [rot("Y", hipyaw + s * 12) for s in (1, -1)]
    else:
        foot_axes = [rot("YXZ", angles[:, 0], -angles[:, 1], angles[:, 2]) for angles in _pair(t, toes)]
    if feet is None:
        return None, foot_axes
    ankles = _pair(t, feet)
    # Turning the foot changes the lowest sole position, especially on toe-off.
    for ankle, basis in zip(ankles, foot_axes):
        ankle[:, 1] = np.maximum(ankle[:, 1], -np.min(basis[:, 1] @ sole().T, axis=1))
    if lock:
        for i, s in enumerate((1, -1)):
            d = pelvis[:, :, 0] * (s * 9.5)
            target = ankles[i]
            r2 = ((hip + d - target)[:, [0, 2]] ** 2).sum(-1)
            ceiling = target[:, 1] - d[:, 1] + np.sqrt(np.maximum(87.95**2 - r2, 0))
            grounded = np.clip((14 - target[:, 1]) / 6, 0, 1)
            hip[:, 1] -= np.maximum(hip[:, 1] - ceiling, 0) * grounded
    return ankles, foot_axes


def _plant(t, hip, pelvis, chest, supports):
    """Lower the hips for wrist supports on the floor or tabletop."""
    anchors = {}
    for side, holds in (supports or {}).items():
        if isinstance(holds, tuple):
            holds = [holds]
        active = np.zeros(len(t), dtype=bool)
        wrist = np.zeros((len(t), 3))
        radial = np.zeros_like(wrist)
        for start, end, x, z, angle, *level in holds:
            interval = (start <= t) & (t <= end)
            if (active & interval).any() or not interval.any():
                raise ValueError("Invalid support interval")
            active |= interval
            wrist[interval] = [x, 3.42 + (level[0] if level else 0.0), z]
            radial[interval] = rot("Y", float(angle))[:, 2]
        anchors[side] = active, wrist, radial
        end_of_arm = (
            15 * pelvis[:, :, 1] + 38 * chest[:, :, 1] + (19 if side == "l" else -19) * chest[:, :, 0]
        )
        d = hip + end_of_arm - wrist
        room = np.maximum(57.95**2 - np.square(d[:, [0, 2]]).sum(1), 0)
        hip[:, 1] -= np.maximum(d[:, 1] - np.sqrt(room), 0) * active
    return anchors


class Geometry:
    """A hierarchy of rigid parts, with one 4x4 transform per frame."""

    def __init__(self, t):
        self.t = t
        self.parts = []
        self.points = {}

    def put(self, shape, origin, basis=None, scale=1.0, shade=1.0):
        n = len(self.t)
        mat = np.tile(np.eye(4), (n, 1, 1))
        mat[:, :3, 3] = origin
        size = np.array(scale)
        mat[:, :3, :3] = (np.eye(3) if basis is None else basis) * (
            size[:, None, :] if size.ndim == 2 else size
        )
        self.parts.append((shape, shade, mat))

    def ball(self, centre, r, basis=None):
        self.put("ball", centre, basis, r)

    def rod(self, a, b, r, shade=1.0, shape="rod"):
        h = length(b - a)[:, 0]
        self.put(
            shape,
            a,
            along(b - a, np.array([0.0, 0.0, 1.0])),
            np.stack([0 * h + r, h, 0 * h + r], axis=1),
            shade,
        )


class Player(Geometry):
    """Left then right, from the performer's perspective.

    Spine columns after frame: pelvis XYZ, chest yaw, lean toward screen left,
    lean toward the lens, optional hip yaw, head yaw and nod. All angles in degrees.
    Hands aim at palm centres. Feet aim at ankle centres (flat ground = 8).
    """

    def __init__(
        self,
        t,
        spine,
        hands,
        feet=None,
        *,
        relative=False,
        elbow=None,
        knee=None,
        toes=None,
        curl=(0.8, 0.8),
        tilt=None,
        tuck=None,
        lock=True,
        lower=None,
        supports=None,
    ):
        super().__init__(t)
        self._hand_info = {}
        self.limb_parts = {}
        body = keys(t, spine)
        hip = body[:, :3].copy()
        yaw, bank, bow = body[:, 3:6].T
        hipyaw = body[:, 6] if body.shape[1] > 6 else yaw
        look = body[:, 7] if body.shape[1] > 7 else yaw
        nod = body[:, 8] if body.shape[1] > 8 else np.zeros_like(yaw)
        chest = rot("ZXY", bank, bow, yaw)
        lean = keys(t, lower) if lower is not None else np.stack((0.50 * bank, 0.50 * bow), axis=-1)
        pelvis = rot("ZXY", lean[:, 0], lean[:, 1], hipyaw)
        # Head can counter-rotate a lean. Allow rolls beyond 90 degrees while airborne.
        if tilt is None:
            head = rot("ZXY", bank * 0.78, bow * 0.80, look) @ rot("X", nod)
        else:
            head = rot("ZXY", *keys(t, tilt).T)
        ankles, foot_axes = _footwork(t, hip, pelvis, hipyaw, feet, toes, lock)
        self.supports = _plant(t, hip, pelvis, chest, supports)
        waist = hip + 15 * pelvis[:, :, 1]
        centre = waist + 38 * chest[:, :, 1]
        neck = centre + 4 * chest[:, :, 1]
        # Tuck the chin in a roll. The upper back bears the load instead
        # of using the crown of the head as a pivot on the floor.
        cervical = chest if tuck is None else chest @ rot("X", keys(t, tuck)[:, 0])
        skull = neck + 8 * cervical[:, :, 1] + 9 * head[:, :, 1] + 2 * head[:, :, 2]
        self.points.update(hip=hip, chest=centre, head=skull, nose=skull + 10 * head[:, :, 2])
        self.put("pelvis", hip, pelvis)
        self.ball(waist, (10.5, 4.7, 7.7), pelvis)
        self.put("chest", waist, chest)
        self.rod(neck - 4 * chest[:, :, 1], skull, 5.85)
        self.put("head", skull, head)
        curls = keys(t, curl)
        hand_goals = _pair(t, hands)
        elbows = _pair(t, elbow) if elbow is not None else None
        knees = _pair(t, knee) if knee is not None else None
        for i, (side, s) in enumerate([("l", 1), ("r", -1)]):
            self.ball(skull + mv(head, [s * 7.86, -1, -0.5]), (1.32, 2.8, 1.62), head)
            outer = s * chest[:, :, 0]
            shoulder = centre + 19 * outer
            pole = (
                (0.60 * outer - chest[:, :, 1] - 0.48 * chest[:, :, 2]) if elbows is None else elbows[i]
            )
            goal = hand_goals[i]
            if relative:
                goal = goal + hip
            # Solve across entry and release as one continuous elbow path.
            # A planted palm turns out from the forearm at its locked wrist.
            reach = 32.6
            if side in self.supports:
                active, wrist, radial = self.supports[side]
                reach = np.where(active[:, None], 27, 32.6)
                goal = np.where(active[:, None], wrist, goal)
            elbow_pos, palm_pos, bend = solve_limb(shoulder, goal, pole, 31, reach)
            wrist_pos = elbow_pos + unit(palm_pos - elbow_pos) * 27
            if side in self.supports:
                palm_pos[active] += 5.6 * radial[active]
            self.limb_parts[side, "arm"] = len(self.parts)
            self.ball(shoulder, 6.95)
            self.put("upper", shoulder, along(elbow_pos - shoulder, -bend))
            self.ball(elbow_pos, 4.64)
            self.put("fore", elbow_pos, along(wrist_pos - elbow_pos, -bend))
            self.ball(wrist_pos, 3.36)
            self.points.update(
                {
                    side + "Shoulder": shoulder,
                    side + "Elbow": elbow_pos,
                    side + "Wrist": wrist_pos,
                    side + "Hand": palm_pos,
                }
            )
            self._hand_info[side] = (
                s,
                wrist_pos,
                palm_pos,
                -0.73 * outer + 0.25 * chest[:, :, 2] + 0.37 * bend,
                curls[:, i],
            )
            if ankles is None:
                # Complete the legs below the frame edge in bust shots.
                ankle = hip + s * 15 * pelvis[:, :, 0] + [0, -85, 0]
                ankle[:, 1] = np.maximum(ankle[:, 1], 8)
            else:
                ankle = ankles[i]
            leg = hip + s * 9.5 * pelvis[:, :, 0]
            pole = pelvis[:, :, 2] + s * 0.29 * pelvis[:, :, 0] if knees is None else knees[i]
            knee_pos, ankle_pos, bend = solve_limb(leg, ankle, pole, 44, 44)
            self.limb_parts[side, "leg"] = len(self.parts)
            self.ball(leg, 7.75)
            self.put("thigh", leg, along(knee_pos - leg, bend))
            self.ball(knee_pos, 6.15)
            self.put("shin", knee_pos, along(ankle_pos - knee_pos, bend))
            self.ball(ankle_pos, 4.25)
            shoe = foot_axes[i]
            self.put("shoe", ankle_pos, shoe)
            self.points.update(
                {
                    side + "Hip": leg,
                    side + "Knee": knee_pos,
                    side + "Ankle": ankle_pos,
                    side + "Toe": ankle_pos + mv(shoe, [0, -6.8, 19]),
                }
            )

    def smooth_roll(self):
        for shape, _, m in self.parts:
            if shape in ("upper", "fore", "thigh", "shin"):
                y = m[:, :3, 1]
                z = transport(y, m[:, :3, 2])
                m[:, :3, 0] = np.cross(y, z)
                m[:, :3, 2] = z

    def translate(self, track):
        """Reposition the performer while respecting any planted hands."""
        delta = keys(self.t, track)
        for active, anchor, _ in self.supports.values():
            double = active[1:] & active[:-1]
            if np.any(abs(np.diff(delta, axis=0)[double]) > 1e-5):
                raise ValueError("Blocking moves a planted hand")
            anchor[active] += delta[active]
        for _, _, m in self.parts:
            m[:, :3, 3] += delta
        for xyz in self.points.values():
            xyz += delta
        return self

    def hands(self, *, final=False):
        """Articulate the palm, four fingers and thumb for a fist, block or planted hand."""
        self.hand_start = len(self.parts)
        for side, (s, wrist_pos, palm_pos, hint, curl) in self._hand_info.items():
            axis = unit(palm_pos - wrist_pos)
            if side in self.supports:
                axis, curl = prepare_support(axis, curl, self.supports[side][0])
                if final:
                    palm_pos[:] = wrist_pos + 5.6 * axis
            palm = empty_palm(axis, hint, self.supports.get(side))
            self.limb_parts[side, "hand"] = len(self.parts)
            self.put("palm", wrist_pos, palm)
            for j, (offset, factor) in enumerate(
                [(-2.91, 0.83), (-1.0, 0.96), (0.94, 1.0), (2.86, 0.92)]
            ):
                e = wrist_pos + mv(palm, [s * offset, 7.6 - abs(offset) * 0.12, 0.15])
                fan = -s * offset * (1 - curl) * 3
                for turn, dist, r in [(72, 3.9, 1.02), (166, 2.6, 0.91), (239, 2.15, 0.8)]:
                    joint = palm @ rot("ZX", fan, curl * turn + 3 + 2 * (3 - j))
                    q = e + factor * dist * joint[:, :, 1]
                    self.rod(e, q, r, shape="digit")
                    e = q
            e = wrist_pos + mv(palm, [s * 2.6, 2.6, 1.25])
            for k, (u, v, w) in enumerate([(4.6, 4.5, 3.0), (4.8, 6.2, 5.0), (3.5, 7.8, 5.8)]):
                goal = np.stack(
                    (
                        s * (u + (1.2 + k * 1.15) * (1 - curl) - k * curl),
                        v + curl * k * 0.52,
                        w * (0.34 + 0.66 * curl),
                    ),
                    axis=-1,
                )
                q = wrist_pos + mv(palm, goal)
                self.rod(e, q, 1.39 - k * 0.15, shape="digit")
                e = q
