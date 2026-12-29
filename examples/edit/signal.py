from cvm.edit.program import Flash, Guidance, Layer, Scene

# 三盏灯按每半秒一拍点亮，依次为左、中、右、全灭、左右、中、全亮、全灭、右、左。点亮时带出暖色光晕，其他部位不动。
instruction = "Run a precisely timed ten-beat warning sequence. Each beat lasts exactly half a second. Turn on only these amber lamps in order: left alone, center alone, right alone, all off, left and right together, center alone, all three on, all off, right alone, left alone. Keep each state steady for its entire beat. Lit lenses emit bright warm light with soft localized spill on the wet metal. Preserve the original lens texture, raindrops, panel and camera."
subject = "the three amber warning lamps on the wet panel"
sound = "Continuous soft rain and low machinery hum."
guidance = Guidance(interior=0.74, exterior=0.84, radius=1, free=2, fade=2)

scene = Scene(
    "Three circular ribbed glass signal lenses sit side by side, deep red on the left, burnt orange in the middle and golden amber on the right. All three remain stationary and dim from frame 0 through 123, with no flash or change of state. Thin rain streaks fall rapidly across the assembly. A bright drop passes the upper left rim of the red lens around frame 33 and another catches the light above it at frame 110. No lens is obscured for a sustained interval.",
    "Locked frontal close-up throughout frames 0 to 123. Preserve the fixed framing, concentric glass ridges, pale reflections across the upper glass, black circular bezels and bolts, shaded top lip and rust trails down the wet blue-gray metal housing.",
    [
        Layer(
            "left",
            "color",
            [168, 10, 60, 24],
            [
                [0, 18, 210, 348, 354],
                [33, 18, 210, 348, 354],
                [66, 18, 210, 348, 354],
                [110, 18, 210, 348, 354],
                [123, 18, 210, 348, 354],
            ],
        ),
        Layer(
            "middle",
            "color",
            [2, 22, 65, 35],
            [
                [0, 498, 213, 348, 357],
                [33, 498, 213, 348, 357],
                [66, 498, 213, 348, 357],
                [110, 498, 213, 348, 357],
                [123, 498, 213, 348, 357],
            ],
        ),
        Layer(
            "right",
            "color",
            [9, 30, 65, 38],
            [
                [0, 975, 216, 348, 354],
                [33, 975, 216, 348, 354],
                [66, 975, 216, 348, 354],
                [110, 975, 216, 348, 354],
                [123, 975, 216, 348, 354],
            ],
        ),
    ],
)

edits = [
    Flash(
        ["left", "middle", "right"],
        12,
        ["100", "010", "001", "000", "101", "010", "111", "000", "001", "100"],
    )
]
