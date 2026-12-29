from cvm.edit.program import Delay, Guidance, Layer, Scene

# 骑手变成三人车队。保留原骑手，复制一个提前 0.75 秒的领骑和一个滞后 0.75 秒的跟骑。三人沿相同路径依次进入、驶离。
instruction = "Turn this single rider into a file of three identical cyclists, each on the same original path at the same speed. Preserve the original rider at exactly the original times. One copy LEADS the original by 0.75 seconds. A second copy FOLLOWS the original by 0.75 seconds. Each copy repeats the original entry from the left, pedaling, wheel motion, contact shadow and exit to the right with that exact offset. Only show a rider when their shifted motion is in frame. The street starts and ends empty. No camera change."
subject = "the single cyclist, the original path and the empty road behind him"
sound = "Soft breeze and distant city hum."
guidance = Guidance(interior=0.86, exterior=0.84, radius=2, free=1, fade=2)

scene = Scene(
    "A helmeted cyclist in a bright orange hooded jacket and dark trousers pedals a black bicycle steadily from left to right. An orange item rides in the front basket. The road is empty at first. The leading shadow appears at the lower left around frame 44, the front wheel enters around 45 and the rider follows around 49. The rear wheel is still clipped at 55 and clears the left edge near 58. The bicycle passes through the middle near 69 and reaches the right third by 77. Its shadow extends forward and down to the frame edge. The front wheel begins leaving around 81, the rider is partly cropped at 88 and the rear wheel clears the right edge around 94. The road stays empty through 123.",
    "Fixed wide lateral view with no pan, tilt or zoom. Preserve the sunlit asphalt, pale paving strip, grass verge, weathered two-tone concrete wall and the sliver of sky and rooftop above it.",
    [
        Layer(
            "rider",
            "color",
            [171, 20, 110, 95],
            [
                [0, 0, 195, 12, 573],
                [42, 0, 195, 12, 573],
                [44, 0, 195, 72, 573],
                [45, 0, 195, 111, 573],
                [49, 0, 195, 297, 573],
                [55, 0, 195, 534, 573],
                [58, 0, 195, 651, 573],
                [62, 114, 195, 699, 573],
                [66, 276, 195, 708, 573],
                [71, 462, 195, 714, 573],
                [75, 618, 195, 711, 573],
                [77, 717, 195, 627, 573],
                [81, 849, 195, 495, 573],
                [85, 993, 195, 351, 573],
                [88, 1107, 195, 237, 573],
                [91, 1212, 195, 132, 573],
                [94, 1320, 195, 24, 573],
                [95, 1332, 195, 12, 573],
                [123, 1332, 195, 12, 573],
            ],
        )
    ],
)

edits = [Delay("rider", -18, 42, 99), Delay("rider", 18, 42, 99)]
