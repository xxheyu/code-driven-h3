from cvm.edit.program import Guidance, Layer, Recolor, Scene

# 城市河堤上跑者的蓝色运动外套只在 1.25–3.75 秒变为明黄，此前、此后恢复原色。保留摆臂、脸、长裤和镜头。
instruction = "Change just the entire jacket to bright lemon yellow from exactly 1.25 seconds through 3.75 seconds. It is the original royal blue before 1.25 and again from 3.75 to the end. Two crisp color switches. Preserve her face, ponytail, arms, black pants, running cadence and tracking view."
subject = "the runner's royal blue jacket, including both sleeves"
sound = "Rhythmic shoe impacts, soft fabric and water in the distance."
detail = "She wears a natural woven running shell. Preserve seam highlights, soft creases, moving hands and dusk exposure. The jacket color switches instantly twice."
guidance = Guidance(interior=0.68, exterior=0.87, radius=1, free=2, fade=3)

scene = Scene(
    "A woman runs steadily to the right in side profile in a vivid royal blue high-collared running jacket, black leggings and white running shoes. Her bent arms pump in opposition to her legs, the near sleeve crossing her torso as the far arm passes behind it. Her jacket rises and falls with each stride and her dark ponytail swings behind her head. Cool, soft dusk light catches the folds of the blue fabric.",
    "Track right alongside the runner, keeping her full body near the center with a little vertical drift. The reddish path and dark bridge railing with square warm yellow lights slide left past her, intermittently hidden by her body. Preserve the water, distant boat, hazy blue-gray skyline and overcast sky moving more slowly in the distance.",
    [
        Layer(
            "coat",
            "cloth",
            [107, 135, 112, 24],
            [
                [0, 619, 130, 325, 343],
                [11, 616, 145, 328, 346],
                [22, 619, 127, 310, 349],
                [33, 601, 133, 343, 361],
                [44, 619, 136, 325, 361],
                [55, 619, 136, 343, 361],
                [66, 667, 154, 307, 364],
                [77, 634, 136, 340, 364],
                [88, 658, 163, 310, 364],
                [99, 631, 127, 337, 358],
                [110, 658, 157, 304, 358],
                [123, 616, 124, 322, 355],
            ],
        )
    ],
)

edits = [Recolor("coat", 30, 90, "#FFF44F", pigments=[[5, 12, 124], [181, 155, 33]])]
