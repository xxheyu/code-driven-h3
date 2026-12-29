from cvm.edit.program import Guidance, Layer, Replay, Scene

# 左缸从原片末态倒流收束到初态，用时 3 秒，保持 1 秒，再正向扩散 1 秒。右缸全程照常扩散。
instruction = "Only the left liquid runs backward. Begin with its fully spread final plume and compress five seconds of its exact curling motion in reverse into the first three seconds, bringing the dye back to its tiny starting shape by 3 seconds. Hold it still until 4 seconds, then let it expand normally for one second. The right vessel always plays forward in original time. Keep all glass edges, lighting and camera still."
subject = "only the left ink plume inside its glass vessel"
sound = "Low laboratory room tone."
guidance = Guidance(interior=0.86, exterior=0.84, radius=1, free=1, fade=2)

scene = Scene(
    "Two adjacent clear rectangular tanks hold still, colorless water. Both are clear through frame 11. Between frames 11 and 22 dark crimson dye enters from above near the right side of the left tank's center and deep blue dye enters near the left side of the right tank's center. By frame 22 both form small horizontal pools just below the surface with thick descending stems and tightly rounded dark lobes reaching y=245. Through frames 33 and 44 the plumes billow outward in nearly mirrored curls, reaching y=345 and y=390 respectively. At frames 55 to 66 the stems stretch into fine threads and the lower clouds broaden into dense rolling folds reaching y=455. Through frames 77 to 99 the surface pools widen, translucent upper loops open up and the heavy lower lobes sink more slowly, particularly on the sides nearest the divider. At frames 110 to 123 the red and blue clouds continue spreading and curling down to about y=560, with fine trailing strands still connecting them to the surface. Both plumes remain separately visible throughout, without crossing the divider or reaching the bottom.",
    "Locked frontal close-up throughout, with no pan, tilt, zoom or cuts. Preserve the pale gray backlit background, brighter toward the lower center, the vertical aqua glass edges and central divider, and the level dark menisci with bright reflections near the top of both tanks.",
    [
        Layer(
            "red",
            "color",
            [160, 9, 55, 12],
            [
                [0, 201, 0, 447, 768],
                [11, 201, 0, 447, 768],
                [22, 201, 0, 447, 768],
                [44, 201, 0, 447, 768],
                [66, 201, 0, 447, 768],
                [88, 201, 0, 447, 768],
                [110, 201, 0, 447, 768],
                [123, 201, 0, 447, 768],
            ],
        ),
        Layer(
            "blue",
            "color",
            [99, 135, 55, 12],
            [
                [0, 696, 0, 444, 768],
                [11, 696, 0, 444, 768],
                [22, 696, 0, 444, 768],
                [44, 696, 0, 444, 768],
                [66, 696, 0, 444, 768],
                [88, 696, 0, 444, 768],
                [110, 696, 0, 444, 768],
                [123, 696, 0, 444, 768],
            ],
        ),
    ],
)

edits = [Replay("red", [[0, 119], [72, 0], [96, 0], [123, 27]])]
