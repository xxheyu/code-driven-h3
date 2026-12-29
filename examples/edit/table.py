from cvm.edit.program import Guidance, Layer, Remove, Scene

# 移除移动的红球及其贴地阴影，恢复连续绿绒。保留白球、黄球、球桌与镜头。
instruction = "Remove the red ball and its cast shadow completely for all five seconds, revealing seamless green felt with the same fine texture. Preserve the white ball, the yellow ball and their shadows, rails, lighting and camera. Nothing new enters the table."
subject = "the red rolling ball and its small cast shadow"
sound = "Quiet pool hall ambience."
detail = "Only the two stationary balls are present. The clean expanse of undisturbed teal billiard cloth between them stays still in the same light for the entire shot."
guidance = Guidance(interior=0.92, exterior=0.74, radius=3, free=1, fade=1)

scene = Scene(
    "A glossy red billiard ball starts barely visible at the lower left, rolls diagonally up and right across the teal felt, rebounds from the right cushion and slows as it travels left toward the far end. It appears smaller as it recedes. Bright rectangular overhead highlights shine on its upper surface and a soft dark shadow follows its base. It passes between the stationary ivory white ball at upper left and golden yellow ball at lower right without touching or obscuring either one.",
    "Keep the fixed low oblique view along the pool table. Preserve the textured green felt, the two stationary balls and their shadows, the raised green cushions, dark polished rails with pale sights, black corner pocket and dim background beyond the brightly lit table.",
    [
        Layer(
            "red",
            "ball",
            [170, 9, 105, 45],
            [
                [0, 0, 488, 208, 280],
                [11, 0, 409, 426, 359],
                [22, 255, 331, 372, 334],
                [33, 414, 256, 360, 322],
                [44, 534, 217, 351, 316],
                [55, 636, 175, 342, 310],
                [66, 711, 148, 333, 304],
                [71, 729, 136, 330, 301],
                [77, 705, 124, 330, 301],
                [88, 645, 115, 324, 298],
                [99, 594, 103, 324, 298],
                [110, 546, 94, 324, 298],
                [123, 507, 88, 318, 295],
            ],
            81,
        )
    ],
)

edits = [Remove("red")]
