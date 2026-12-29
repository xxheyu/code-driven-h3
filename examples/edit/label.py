from cvm.edit.program import Guidance, Layer, Print, Scene

# 在移动纸箱正面白标签的中央印上黑色粗体 K7-42，始终贴合标签，字序、大小和位置稳定。不得推近镜头。
instruction = "Print the exact five black characters K7-42 on a single line centered on the moving white label, bold sans serif, large and legible in every frame. No other writing. Keep the label dimensions and perspective locked to the moving box. Preserve the conveyor, cardboard, motion and framing. Never zoom."
subject = "the blank white rectangular label on the moving parcel"
sound = "Soft mechanism hum and conveyor rollers."
detail = "The dark ink follows creases and shading in the original matte paper. The box and label edges keep their original natural color and softness."
guidance = Guidance(interior=0.66, exterior=0.74, radius=1, free=2, fade=3)

scene = Scene(
    "A taped brown cardboard carton travels steadily to the right on a dark conveyor. A blank white rectangular sheet with faint creases and a soft diagonal shadow stays fixed to its front face, tilted slightly clockwise. The carton starts partly beyond the left edge and its right side moves out of view, cropping the right edge of the paper near the end.",
    "Keep the camera fixed and preserve the moving belt, the worn black machinery behind the carton, the gray roller housing revealed on the left and hidden on the right, and the overhead highlights on the packing tape.",
    [
        Layer(
            "paper",
            "label",
            [0, 179, 0, 160],
            [
                [0, 15, 311, 634, 378],
                [11, 75, 311, 638, 378],
                [22, 135, 311, 643, 378],
                [33, 195, 310, 646, 379],
                [44, 255, 310, 650, 379],
                [55, 321, 309, 652, 380],
                [66, 381, 309, 654, 380],
                [77, 446, 309, 656, 380],
                [88, 508, 308, 658, 381],
                [99, 569, 307, 658, 382],
                [110, 635, 306, 660, 383],
                [123, 707, 296, 637, 393],
            ],
        )
    ],
)

edits = [Print("paper", "K7-42")]
