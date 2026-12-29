from cvm.edit.program import Guidance, Layer, Replay, Scene

# 从第一次完整团身跳的起跳点开始。1.5–3 秒定格在团身最高点，3–4 秒退回起跳点，最后 1 秒再跳到最高点。海浪保持原速。
instruction = "Use the first complete tucked jump after the opening descent. Start with the acrobat on the compressed mat, take off to reach the tucked apex at 1.50 seconds and hold that exact pose perfectly still in mid-air until 3 seconds. Rewind only the jumper and mat to the same takeoff at 4 seconds, then repeat the ascent to the identical tucked apex at 5 seconds. The ocean and breaking waves on both sides must play forward at the original speed at all times, including throughout the freeze. Keep the fixed camera."
subject = "the acrobat and the elastic mat beneath him"
sound = "Continuous ocean surf and breeze."
guidance = Guidance(interior=0.86, exterior=0.84, radius=2, free=1, fade=2)

scene = Scene(
    "A barefoot athlete in a fluorescent yellow-green shirt and black shorts bounces in left profile on a round trampoline. Already airborne at frame 0, he crests near 11 and descends through 22, sweeping his arms behind him. The bed sinks and the near rim hides his lower legs at 33. For the first full tuck he takes off around frame 36, pulls both knees up by 44 and reaches the apex around frame 48. He swings his arms back and opens out on the descent through 55. The bed dips deeply at 66, hiding his legs. He repeats the tuck through 77, peaks near 82 and descends through 88, drifting left. After another deep compression at 99 he rises straight through 110, crests near 115 and descends with arms down at 123.",
    "Locked wide side view. Preserve the clear blue sky, level ocean horizon, breaking waves, sandy beach, stationary metal trampoline frame and its shadow. The dark bed flexes under the jumper.",
    [
        Layer(
            "jumper",
            "actor",
            [24, 46, 85, 105],
            [
                [0, 597, 150, 165, 354],
                [5, 594, 63, 165, 360],
                [11, 588, 36, 162, 342],
                [16, 591, 60, 168, 360],
                [22, 603, 162, 162, 351],
                [27, 606, 276, 165, 330],
                [31, 576, 336, 153, 246],
                [33, 555, 288, 162, 300],
                [36, 552, 207, 171, 366],
                [40, 552, 105, 183, 357],
                [44, 561, 72, 186, 264],
                [48, 561, 48, 186, 255],
                [51, 567, 60, 186, 273],
                [55, 591, 141, 168, 315],
                [59, 597, 240, 174, 351],
                [63, 579, 342, 159, 255],
                [66, 549, 339, 174, 237],
                [70, 543, 213, 180, 366],
                [74, 534, 132, 195, 327],
                [77, 537, 96, 189, 303],
                [82, 543, 60, 183, 273],
                [85, 552, 81, 171, 294],
                [88, 549, 129, 162, 321],
                [92, 543, 219, 177, 360],
                [96, 510, 333, 165, 270],
                [99, 492, 324, 171, 258],
                [102, 495, 231, 174, 363],
                [106, 501, 135, 180, 366],
                [110, 507, 87, 174, 354],
                [115, 522, 57, 165, 366],
                [119, 549, 78, 144, 369],
                [123, 570, 141, 114, 354],
            ],
        )
    ],
)

edits = [
    Replay(
        "jumper",
        [[0, 30], [36, 47], [72, 47], [96, 30], [119, 47], [123, 47]],
        regions=[[490, 40, 811, 585], [355, 523, 961, 684]],
    )
]
