from cvm.edit.program import Guidance, Layer, Roll, Scene

# 保留滚动的橙色篮球。第 1 秒从左上方进入同大小蓝球，沿画面上部向右斜穿，第 3 秒折返，4.5 秒从左侧离开。保留场线和原球轨迹。
instruction = "Keep the original orange basketball rolling exactly as before. Add one royal blue basketball with black seams of the same diameter only from 1.00 until 4.50 seconds. It enters at the upper left, rolls diagonally to the upper right at 3.00 seconds, then immediately rolls back left and exits by 4.50 seconds. Keep it above the original without a collision. Match the contact shadow and rolling rotation, preserve court lines and framing."
subject = "the open floor above the original rolling orange basketball"
sound = "Rolling rubber on wood and distant reverberant gym sounds."
detail = "Two real spinning basketballs on the same polished wood. The new one has deep blue leather, a fine pebble grain and recessed black curved seams. Give it a soft attached shadow in the same direction and a faint reflection. It catches brief streaks of window light. The far court is otherwise empty."
guidance = Guidance(interior=0.73, exterior=0.87, radius=1, free=2, fade=2)

scene = Scene(
    "A single dark orange basketball with black curved seams rolls steadily rightward across the polished wood floor, rotating clockwise and slowing slightly. It crosses the white court line, darkens in shade and catches sunlight again. The ball stays about 136 pixels across, becomes partly cropped at the right edge and rolls completely out of view around frame 100. Its contact shadow, longer shadow to the lower right and faint reflection move with it.",
    "Hold the camera still. Preserve the glossy wooden floorboards, white line, dark far boundary, bright patches of window light, diagonal shadows and reflected window grid. The empty court remains visible after the ball exits.",
    [
        Layer(
            "orange",
            "ball",
            [170, 5, 111, 26],
            [
                [0, 120, 350, 168, 170],
                [11, 262, 350, 168, 170],
                [22, 402, 349, 168, 170],
                [33, 540, 349, 168, 170],
                [44, 675, 349, 168, 170],
                [55, 808, 349, 168, 170],
                [66, 940, 348, 168, 170],
                [77, 1069, 348, 168, 170],
                [86, 1171, 348, 168, 170],
                [88, 1193, 348, 151, 170],
                [99, 1314, 348, 30, 170],
                [102, 1343, 348, 1, 170],
                [110, 1343, 348, 1, 170],
                [123, 1343, 348, 1, 170],
            ],
            68,
        )
    ],
)

edits = [Roll("orange", [[24, -120, 260], [72, 1240, 170], [108, -120, 260]], texture_end=82)]
