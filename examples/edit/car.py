from cvm.edit.program import Guidance, Layer, Replay, Scene

# 红色跑车沿原方向驶到第 2 秒的位置，原地停 1 秒，随后沿原路倒回起点。车头朝向不变，背景照常运动。
instruction = "Drive right on the original trajectory for two seconds. Brake and hold completely still at that exact position from 2.0 to 3.0 seconds. Then reverse along the same path to the starting point at 5.0 seconds with the nose always facing right. The trees continue moving forward in time, camera stays locked."
subject = "the red coupe and its contact shadow"
sound = "Quiet motor, rolling tires, wind in trees."
detail = "Show exactly one vehicle. At the end only its front portion remains visible at the left. The road behind is empty. The camera stays absolutely still."
guidance = Guidance(interior=0.79, exterior=0.74, radius=3, free=1, fade=2)

scene = Scene(
    "A glossy red vintage fastback coupe enters nose first from the left in side profile. Its long hood, silver window trim, dark cabin, sloping tail and chrome bumpers come into view as it rolls right across the painted track markings. The black tires and silver wire wheels turn as the car slows to a stop near the center and holds there. A soft dark contact shadow follows beneath the chassis and wheels.",
    "Keep the camera locked in a wide side view. Preserve the gray asphalt and worn white track markings, the horizontal metal guardrail, pale grass and dense dark green trees behind it. Keep the diffuse daylight and soft reflections on the body and glass.",
    [
        Layer(
            "coupe",
            "car",
            [170, 6, 117, 35],
            [
                [0, 0, 170, 441, 323],
                [11, 0, 170, 555, 323],
                [22, 0, 170, 663, 323],
                [33, 0, 170, 762, 323],
                [44, 0, 170, 861, 323],
                [55, 0, 170, 963, 323],
                [66, 0, 170, 1050, 323],
                [77, 66, 170, 1062, 323],
                [88, 117, 170, 1065, 323],
                [99, 147, 170, 1062, 323],
                [110, 147, 170, 1065, 323],
                [123, 147, 170, 1065, 323],
            ],
            outline=[
                [-903, 327],
                [-849, 298],
                [-665, 215],
                [-603, 196],
                [-473, 193],
                [-438, 204],
                [-353, 276],
                [-167, 284],
                [-66, 302],
                [-59, 323],
                [-2, 347],
                [13, 387],
                [-43, 406],
                [-255, 434],
                [-745, 433],
                [-914, 380],
            ],
            wheels=[[-173, 406, 68], [-703, 406, 68]],
        )
    ],
)

edits = [Replay("coupe", [[0, 0], [48, 48], [72, 48], [120, 0], [123, 0]])]
