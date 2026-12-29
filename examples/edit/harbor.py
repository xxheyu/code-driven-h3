from cvm.edit.program import Guidance, Layer, Recolor, Scene

# 把红船身改成钴蓝，水中的红色倒影同步变蓝并保留波纹。白色上层、缆绳、远岸都保持原样。
instruction = "Change the red hull to saturated cobalt blue and its entire rippling red reflection to the corresponding broken blue reflection. The hull and every reflected fragment stay blue from beginning to end. Preserve the white trim, cabin, rocking, ropes, silver water, shore and moving wave highlights."
subject = "the red hull and its reflected color in the water"
sound = "Water lapping against the hull and quiet rigging."
detail = "Keep the white stripe, faded varnish, subtle highlights, trim, rippled water and the small orange life preserver. The entire take is photographed from one position."
guidance = Guidance(interior=0.53, exterior=0.74, radius=1, free=3, fade=3)

scene = Scene(
    "A small fishing boat floats broadside with its high bow on the left and stern on the right. The deep red hull has a curved white stripe and dark trim at the waterline. The boat drifts a few pixels to the right with a slight bob while held by its mooring lines. Below the hull the dark red reflection stretches and contracts as horizontal ripples break it into uneven bands, intermittently revealing pale water.",
    "Keep the camera locked on the harbor. Preserve the white wheelhouse with dark windows, wooden door, orange life ring and red roof, the mast, railings, green deck equipment, ropes and stern fittings. Retain the stone quay, yellow post and hanging black tire behind the boat, the small foreground quay edge at lower left, and the moving silver gray water with distorted reflections of the cabin, mast and quay in soft daylight.",
    [
        Layer(
            "hull",
            "color",
            [170, 7, 79, 17],
            [
                [0, 162, 225, 939, 192],
                [11, 162, 225, 939, 192],
                [22, 162, 225, 939, 192],
                [33, 165, 225, 939, 192],
                [44, 165, 225, 939, 192],
                [55, 168, 225, 939, 192],
                [66, 168, 225, 939, 192],
                [77, 168, 225, 939, 192],
                [88, 171, 225, 939, 192],
                [99, 171, 225, 939, 192],
                [110, 171, 225, 939, 192],
                [123, 174, 225, 939, 192],
            ],
            protect=[[648, 200, 756, 313]],
        ),
        Layer(
            "reflection",
            "reflection",
            [168, 8, 43, 10],
            [
                [0, 153, 417, 957, 258],
                [11, 153, 417, 957, 279],
                [22, 153, 417, 957, 273],
                [33, 156, 417, 957, 279],
                [44, 156, 417, 957, 270],
                [55, 159, 417, 957, 267],
                [66, 159, 417, 957, 267],
                [77, 159, 417, 957, 279],
                [88, 162, 417, 957, 270],
                [99, 162, 417, 957, 273],
                [110, 162, 417, 957, 270],
                [123, 165, 417, 957, 273],
            ],
            protect=[[644, 514, 743, 604], [525, 604, 1110, 720]],
        ),
    ],
)

edits = [
    Recolor("hull", 0, 124, "#0047AB", pigments=[[103, 5, 5], [7, 42, 113]]),
    Recolor("reflection", 0, 124, "#0047AB", pigments=[[57, 16, 14], [14, 31, 63]]),
]
