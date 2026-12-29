from cvm.edit.program import Guidance, Layer, Recolor, Scene, Stripe

# 三名同色上衣的舞者中，只将中间舞者的上衣改为青绿，胸口加一条宽白横带。其他两人保持红衣，动作和构图不变。
instruction = "Only the middle dancer wears a turquoise T-shirt with one wide white horizontal stripe across her chest for the full clip. Both other dancers keep their solid red shirts. Preserve the distinct faces, all three original movements, fingers, legs and the wide composition."
subject = "the red T-shirt of only the middle dancer"
sound = "Rapid foot shuffles, shoe squeaks on wood, room tone."
guidance = Guidance(interior=0.39, exterior=0.7, radius=1, free=5, fade=4)

scene = Scene(
    "Three women in bright red short-sleeved shirts and black pants dance facing the camera. The two larger dancers stand at front left and front right in dark sneakers, with a third farther back between them in white shoes. They step out to one side, bring their feet together, lift alternating knees and reverse direction, swinging bent arms up and down across their shirts. They reach forward, then plant their feet wide and twist toward screen right, hair swinging. Forearms and the left dancer's loose dark hair briefly cover parts of the shirts.",
    "Keep the wide frontal camera fixed and all three dancers in full view. Preserve the bright studio with a white brick section on the rear wall, pale walls, ceiling beams, strip lights, ceiling-mounted projector and tall mirror panels along the right wall. Soft even overhead light creates shifting shadows and faint reflections beneath the dancers on the polished wooden floor.",
    [
        Layer(
            "left",
            "cloth",
            [169, 4, 141, 27],
            [
                [0, 111, 192, 312, 249],
                [11, 120, 192, 303, 255],
                [22, 105, 192, 324, 252],
                [33, 96, 189, 300, 261],
                [44, 132, 192, 291, 255],
                [55, 120, 198, 315, 255],
                [66, 126, 195, 300, 252],
                [77, 126, 195, 303, 255],
                [88, 108, 201, 297, 261],
                [99, 144, 195, 294, 255],
                [110, 99, 195, 318, 255],
                [123, 132, 207, 297, 258],
            ],
        ),
        Layer(
            "middle",
            "cloth",
            [169, 4, 141, 27],
            [
                [0, 546, 234, 258, 213],
                [11, 552, 234, 267, 216],
                [22, 546, 228, 255, 213],
                [33, 534, 237, 252, 216],
                [44, 558, 231, 249, 213],
                [55, 558, 237, 252, 213],
                [66, 540, 231, 279, 216],
                [77, 543, 228, 255, 216],
                [88, 528, 240, 258, 219],
                [99, 552, 234, 255, 216],
                [110, 537, 231, 264, 216],
                [123, 555, 249, 246, 213],
            ],
        ),
        Layer(
            "right",
            "cloth",
            [169, 4, 141, 27],
            [
                [0, 873, 183, 306, 246],
                [11, 909, 183, 300, 249],
                [22, 888, 177, 288, 255],
                [33, 858, 180, 318, 252],
                [44, 924, 186, 285, 246],
                [55, 882, 192, 312, 249],
                [66, 870, 180, 327, 252],
                [77, 897, 183, 288, 249],
                [88, 849, 192, 318, 252],
                [99, 900, 183, 300, 252],
                [110, 885, 183, 315, 252],
                [123, 912, 201, 285, 249],
            ],
        ),
    ],
)

edits = [
    Recolor("middle", 0, 124, "#20D5C3", pigments=[[154, 9, 24], [12, 132, 127]]),
    Stripe("middle", 0.42, 0.20),
]
