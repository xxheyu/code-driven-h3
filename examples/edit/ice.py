from cvm.edit.program import Guidance, Layer, Passes, Scene

# 红衣选手提前 2 秒从左滑到右，删除原本中途的滑行。片尾再从右向左滑回。影子随行，远处蓝衣选手和冰面场线始终保留。
instruction = "Move the foreground red skater's entire pass two seconds earlier. They skate left to right near the start and completely exit. Erase the original middle pass with every trace of its shadow, leaving the foreground rink empty from 1.70 to 3.30 seconds. A second pass starts 1.33 seconds later than the original pass, this time horizontally mirrored so the same skater faces and skates to the left from the right edge near the end. Let the shadow and reflections follow. The distant blue athlete plays forward exactly as in the original throughout. Keep the camera, boards, ice markings and lighting."
subject = "only the red foreground skater and that skater's shadow and reflection on the ice"
sound = "Quiet spacious indoor rink ambience."
guidance = Guidance(interior=0.87, exterior=0.84, radius=2, free=2, fade=2)

scene = Scene(
    "A red-suited speed skater races left to right across the near ice in a low tuck, head forward and hands behind the back. Estimated first visible frame 54 at the left edge. At 55 only the head and part of the body are in view. The whole skater is visible by about 60, crossing the red center stripe head first at 66 with the rear skate lifting, then stretching the pushing leg back. At 77 the head is already partly beyond the right edge. Estimated last visible frame 82, fully out by 83 and absent through 123. A dark blue skater remains visible along the far boards throughout, moving left, then slowing near the left side and leaning into a turn. The two remain separated in depth and do not overlap.",
    "Locked wide view throughout. Preserve the roof trusses, lights, scoreboard, white rink boards, blue and red markings, center circle and glossy ice with elongated reflections and the moving shadow beneath the near skater.",
    [
        Layer(
            "skater",
            "color",
            [167, 10, 75, 28],
            [
                [0, 0, 336, 12, 432],
                [53, 0, 336, 12, 432],
                [54, 0, 336, 60, 432],
                [55, 0, 336, 132, 432],
                [58, 0, 336, 309, 432],
                [60, 0, 336, 426, 432],
                [63, 204, 336, 396, 432],
                [66, 438, 336, 336, 432],
                [69, 579, 336, 375, 432],
                [72, 741, 336, 399, 432],
                [75, 906, 336, 423, 432],
                [77, 1014, 336, 330, 432],
                [79, 1116, 336, 228, 432],
                [81, 1230, 336, 114, 432],
                [82, 1281, 336, 63, 432],
                [83, 1332, 336, 12, 432],
                [123, 1332, 336, 12, 432],
            ],
        ),
        Layer(
            "far",
            "color",
            [104, 137, 61, 24],
            [
                [0, 450, 252, 63, 111],
                [11, 438, 252, 63, 111],
                [22, 408, 252, 72, 111],
                [33, 378, 252, 69, 111],
                [44, 348, 252, 69, 111],
                [55, 321, 252, 72, 114],
                [66, 297, 252, 72, 117],
                [77, 273, 252, 72, 120],
                [88, 249, 252, 72, 123],
                [99, 237, 252, 66, 123],
                [110, 228, 252, 66, 123],
                [123, 225, 252, 75, 126],
            ],
        ),
    ],
)

edits = [Passes("skater", 48, 32, 50, 87)]
