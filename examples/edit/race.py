from cvm.edit.program import Guidance, Lane, Layer, Scene

# 保留跟车镜头。1.5 秒时蓝车冲到画宽 65% 处领先，3.5 秒时红车冲到 82% 处反超。最后两车并排到达 82% 处。
instruction = "Keep the original moving overhead tracking camera, road and lanes. Stage two clear changes of leader. Start at the original positions. By 1.50 seconds the lower blue car pulls ahead, with its center at 65 percent of frame width while the upper red car stays at 30 percent. The blue car maintains that 65 percent screen position while red surges past it to 82 percent of frame width at 3.50 seconds. In the last 1.50 seconds blue catches up and the two cars finish exactly side by side, centered at 82 percent. Smooth uninterrupted racing, one red car and one blue car. Keep both following their original lanes."
subject = "the two racing vehicles in their original lanes"
sound = "Soft race track ambience and a distant motor hum."
guidance = Guidance(interior=0.88, exterior=0.84, radius=1, free=1, fade=2)

scene = Scene(
    "Two sports cars with rear wings race to the right in parallel lanes. The red car in the upper lane leads the blue car in the lower lane by almost a car length at frame 0. The gap narrows gradually through 55, then more quickly through 88 and 110. At frame 123 the blue nose is only about a fifth of a car length behind the red nose. Neither crosses the double white lines or passes the other. Both cars, their wheels and their short dark shadows remain visible and separate throughout.",
    "Near-vertical aerial tracking shot moving right with the cars. The red car stays near the left quarter of the frame through 55, then both drift right in frame and the blue car gains more ground. The road shifts slightly up at first, down through about 77, then slightly up again. Preserve the gray asphalt, long tire marks and seams, double white center lines, white edge barriers and narrow grassy verges. Pole shadows sweep left across the road, exiting at the left edge near frame 0, crossing the view around 33 to 55 and again around 88 to 110.",
    [
        Layer(
            "upper",
            "car",
            [168, 9, 100, 65],
            [
                [0, 204, 183, 228, 123],
                [11, 204, 177, 228, 123],
                [22, 198, 180, 228, 123],
                [33, 195, 186, 228, 123],
                [44, 198, 192, 228, 123],
                [55, 204, 198, 228, 123],
                [66, 216, 204, 228, 123],
                [77, 237, 204, 228, 123],
                [88, 264, 204, 228, 123],
                [99, 300, 201, 228, 123],
                [110, 339, 198, 228, 123],
                [123, 393, 201, 228, 123],
            ],
            outline=[
                [-94, -23],
                [-64, -32],
                [41, -32],
                [79, -27],
                [92, -12],
                [92, 13],
                [78, 29],
                [43, 32],
                [-63, 32],
                [-94, 24],
            ],
        ),
        Layer(
            "lower",
            "car",
            [101, 130, 95, 55],
            [
                [0, 39, 426, 234, 123],
                [11, 42, 420, 234, 123],
                [22, 45, 423, 234, 123],
                [33, 51, 432, 234, 123],
                [44, 60, 441, 234, 123],
                [55, 81, 453, 234, 123],
                [66, 105, 465, 234, 123],
                [77, 138, 474, 234, 123],
                [88, 177, 480, 234, 123],
                [99, 225, 483, 234, 123],
                [110, 279, 489, 234, 123],
                [123, 351, 498, 234, 123],
            ],
            outline=[
                [-94, -23],
                [-64, -32],
                [41, -32],
                [79, -27],
                [92, -12],
                [92, 13],
                [78, 29],
                [43, 32],
                [-63, 32],
                [-94, 24],
            ],
        ),
    ],
)

edits = [
    Lane("upper", [[0, -1], [36, 30], [84, 82], [119, 82], [123, 82]]),
    Lane("lower", [[0, -1], [36, 65], [84, 65], [119, 82], [123, 82]]),
]
