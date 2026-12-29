from cvm.edit.program import Guidance, Layer, Replay, Scene

# 前 2 秒仅左侧运动员推举，2–4 秒仅右侧推举，最后 1 秒两人同时继续。停止时保持当时的姿势。
instruction = "From 0 to 2 seconds only the left athlete performs the first two seconds of their own presses. The right athlete holds the opening pose perfectly still. From 2 to 4 seconds freeze the left athlete in the exact pose reached at 2 seconds while the right athlete performs their first two seconds. From 4 to 5 seconds both continue together from their respective 2 second poses. Keep both pairs of dumbbells attached to their hands and preserve the entire framing."
subject = "the two separate athletes, including the dumbbells in their hands"
sound = "Steady low ventilation, distant indistinct gym ambience."
guidance = Guidance(interior=0.87, exterior=0.84, radius=1, free=1, fade=2)

scene = Scene(
    "Two athletes face the camera with feet planted apart, each pressing two black dumbbells overhead. The man in a red shirt and black shorts stands on the left and the woman in a blue shirt and black leggings on the right. They start with elbows bent out and weights beside their shoulders, dip slightly at the knees and drive the weights up and inward to nearly straight arms at frame 22. They lower through frame 33 to shoulder level by 44, dip again around 55 and press through 66 to full reach around 72. The weights are still high at 77 and descend through 88 to shoulder level at 99. They begin the third drive by 110 and reach overhead again at 123. The dumbbells partly cover the hands and stay on either side of the heads, with both athletes separate and fully visible throughout.",
    "Locked wide frontal view. Preserve the dark rubber floor, gray concrete wall, left column, exposed dark ceiling with ducts and bright lights, and the wall cabinet at the far right.",
    [
        Layer(
            "left",
            "actor",
            [170, 9, 85, 45],
            [
                [0, 108, 231, 294, 519],
                [6, 108, 231, 294, 519],
                [11, 105, 219, 297, 531],
                [16, 108, 156, 294, 594],
                [22, 123, 135, 267, 615],
                [27, 120, 135, 273, 615],
                [33, 111, 183, 291, 567],
                [39, 108, 222, 294, 528],
                [44, 105, 231, 297, 519],
                [50, 105, 231, 297, 519],
                [55, 105, 231, 297, 519],
                [60, 105, 210, 297, 540],
                [66, 114, 162, 285, 588],
                [72, 123, 135, 267, 615],
                [77, 120, 144, 273, 606],
                [83, 111, 183, 291, 567],
                [88, 105, 216, 297, 534],
                [94, 105, 231, 297, 519],
                [99, 105, 231, 297, 519],
                [105, 105, 231, 297, 519],
                [110, 105, 225, 297, 525],
                [116, 111, 165, 291, 585],
                [123, 123, 135, 267, 615],
            ],
        ),
        Layer(
            "right",
            "actor",
            [101, 129, 75, 45],
            [
                [0, 891, 273, 288, 474],
                [6, 891, 273, 288, 474],
                [11, 888, 249, 291, 498],
                [16, 894, 201, 285, 546],
                [22, 912, 180, 258, 567],
                [27, 909, 180, 261, 567],
                [33, 897, 225, 282, 522],
                [39, 891, 264, 288, 483],
                [44, 891, 273, 288, 474],
                [50, 891, 273, 288, 474],
                [55, 891, 273, 288, 474],
                [60, 891, 249, 288, 498],
                [66, 900, 204, 276, 543],
                [72, 912, 180, 258, 567],
                [77, 909, 189, 261, 558],
                [83, 897, 225, 282, 522],
                [88, 891, 261, 288, 486],
                [94, 891, 273, 288, 474],
                [99, 891, 273, 288, 474],
                [105, 891, 273, 288, 474],
                [110, 891, 264, 288, 483],
                [116, 897, 207, 282, 540],
                [123, 912, 180, 258, 567],
            ],
        ),
    ],
)

edits = [
    Replay("left", [[0, 0], [48, 48], [96, 48], [123, 75]]),
    Replay("right", [[0, 0], [48, 0], [96, 48], [123, 75]]),
]
