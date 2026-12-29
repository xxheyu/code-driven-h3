from cvm.edit.program import Guidance, Impact, Layer, Scene

# 在原白球 2.5 秒时的路线上放一颗静止红球。2.5 秒正碰后白球立刻停下，红球接过速度沿原方向滚走。
instruction = "Add exactly one solid red billiard ball of the same size. It waits completely still immediately ahead of where the white ball will be at 2.50 seconds, exactly one ball diameter farther down the path. White rolls as before until a head-on collision at 2.50 seconds. White then stops dead at that contact position. Red immediately takes over white's speed and direction and rolls away to the right along the same line. Both balls are solid, tangent at impact and never overlap. Match shadows and table light."
subject = "the original moving white ball and the empty part of its path"
sound = "Low distant conversation in a quiet pool hall."
guidance = Guidance(interior=0.83, exterior=0.84, radius=2, free=2, fade=2)

scene = Scene(
    "A single ivory white cue ball rolls steadily to the right across green felt, drifting slightly toward the camera and gradually slowing. It starts already moving at frame 0, passes the horizontal midpoint around frame 46 and is still moving slightly at 123. The entire ball stays visible with a bright highlight and a shaded lower edge. No strike, collision or occlusion is visible.",
    "Fixed low table-level close-up with shallow depth of field throughout. Preserve the felt texture, small contact shadow, horizontal cushion, warm blurred lights and the out-of-focus person leaning left with a cue behind the distant rail.",
    [
        Layer(
            "cue",
            "ball",
            [13, 47, 0, 105],
            [
                [0, 111, 316, 192, 192],
                [11, 229, 318, 192, 192],
                [22, 345, 320, 192, 192],
                [33, 458, 322, 192, 192],
                [44, 560, 323, 192, 192],
                [55, 653, 324, 192, 192],
                [66, 729, 325, 192, 192],
                [77, 801, 325, 192, 192],
                [88, 864, 326, 192, 192],
                [99, 917, 327, 192, 192],
                [110, 956, 327, 192, 192],
                [123, 992, 328, 192, 192],
            ],
            83,
        )
    ],
)

edits = [Impact("cue", 60)]
