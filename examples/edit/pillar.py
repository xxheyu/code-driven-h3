from cvm.edit.program import Guidance, Layer, Recolor, Scene

# 只将骑手的橙色上衣变为鲜紫色，遮挡前后保持一致。桥柱须始终遮住经过的身体，保留车轮和头盔。
instruction = "Replace the cyclist's orange windbreaker with saturated purple on every visible frame. Before occlusion and after he reappears it is the same purple garment. Keep the opaque foreground pillar in front, bicycle spokes, white helmet, skin, pedaling and background unchanged."
subject = "only the orange jacket on the cyclist behind the pillar"
sound = "Subtle bicycle chain, freewheel and distant traffic."
guidance = Guidance(interior=0.44, exterior=0.7, radius=1, free=5, fade=4)

scene = Scene(
    "A cyclist in a bright burnt-orange jacket, white vented helmet, dark glasses, black trousers and gloves pedals a dark bicycle from left to right. The rider leans forward with both arms reaching to the handlebars. The broad concrete pillar progressively hides the bicycle and rider, completely covering the jacket before the forward sleeve and torso emerge on the right. The cyclist turns slightly toward the camera and grows larger while continuing right.",
    "Hold the camera fixed beneath the bridge. Preserve the pale concrete pillar in the foreground as it occludes the rider, the dark overhead steel beams, shaded pavement, bare trees and distant traffic on the left, and the receding metal railing against bright overcast daylight on the right. Keep the soft shade under the bridge.",
    [
        Layer(
            "coat",
            "cloth",
            [0, 19, 145, 61],
            [
                [0, 197, 325, 218, 175],
                [11, 272, 328, 215, 181],
                [22, 344, 334, 215, 184],
                [33, 416, 334, 176, 190],
                [44, 485, 334, 107, 193],
                [55, 560, 331, 215, 196],
                [66, 743, 328, 116, 196],
                [77, 743, 322, 194, 202],
                [88, 773, 313, 242, 211],
                [99, 836, 307, 254, 214],
                [110, 905, 292, 263, 223],
                [123, 980, 277, 278, 232],
            ],
        )
    ],
)

edits = [Recolor("coat", 0, 124, "#8000CC", pigments=[[190, 74, 26], [112, 34, 151]])]
