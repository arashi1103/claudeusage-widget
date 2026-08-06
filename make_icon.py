"""Renders the widget's own in-app mascot (the exact SVG geometry used in
widget.py's buildMascot()) as a standalone icon.ico / icon.png, on a soft
pastel badge so it stays visible on both light and dark taskbars."""
from PIL import Image, ImageDraw

SIZE = 512
s = SIZE / 100.0


def pt(x, y):
    return (x * s, y * s)


def quad(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def cubic(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt ** 3 * p0[0] + 3 * mt ** 2 * t * p1[0] + 3 * mt * t ** 2 * p2[0] + t ** 3 * p3[0]
        y = mt ** 3 * p0[1] + 3 * mt ** 2 * t * p1[1] + 3 * mt * t ** 2 * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return pts


# --- body silhouette: exact path from buildMascot() ---
# M22 60 Q19 49 30 48 Q33 38 46 40 Q50 33 54 40 Q67 38 70 48 Q81 49 78 60
# L78 84 Q78 96 64 96 L36 96 Q22 96 22 84 Z
body_pts = []
body_pts += quad((22, 60), (19, 49), (30, 48))
body_pts += quad((30, 48), (33, 38), (46, 40))
body_pts += quad((46, 40), (50, 33), (54, 40))
body_pts += quad((54, 40), (67, 38), (70, 48))
body_pts += quad((70, 48), (81, 49), (78, 60))
body_pts += [(78, 60), (78, 84)]
body_pts += quad((78, 84), (78, 96), (64, 96))
body_pts += [(64, 96), (36, 96)]
body_pts += quad((36, 96), (22, 96), (22, 84))
body_pts += [(22, 84), (22, 60)]

# --- hair bang: exact path from buildMascot() ---
# M29 31 C27 15,41 6,56 8 C72 11,83 18,85 23 C87 26,83 30,77 27
# C66 22,54 18,42 24 C37 27,32 30,29 31 Z
hair_pts = []
hair_pts += cubic((29, 31), (27, 15), (41, 6), (56, 8))
hair_pts += cubic((56, 8), (72, 11), (83, 18), (85, 23))
hair_pts += cubic((85, 23), (87, 26), (83, 30), (77, 27))
hair_pts += cubic((77, 27), (66, 22), (54, 18), (42, 24))
hair_pts += cubic((42, 24), (37, 27), (32, 30), (29, 31))

CREAM = (253, 246, 234, 255)
CREAM_LINE = (221, 208, 182, 255)
HAIR = (95, 216, 205, 255)       # teal, the widget's own accent color
BROWN = (74, 63, 40, 255)
MOUTH = (169, 143, 102, 255)
BLUSH = (255, 214, 214, 200)
BG1 = (234, 252, 251, 255)
BG2 = (200, 241, 236, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
grad = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
gd = ImageDraw.Draw(grad)
for row in range(SIZE):
    gd.line([(0, row), (SIZE, row)], fill=lerp(BG1, BG2, row / SIZE))
mask = Image.new("L", (SIZE, SIZE), 0)
ImageDraw.Draw(mask).ellipse([4, 4, SIZE - 4, SIZE - 4], fill=255)
img.paste(grad, (0, 0), mask)

draw = ImageDraw.Draw(img)
draw.ellipse([4, 4, SIZE - 4, SIZE - 4], outline=HAIR, width=max(2, int(2.4 * s)))

lw = max(2, int(1.8 * s))

# body
draw.polygon([pt(*p) for p in body_pts], fill=CREAM, outline=CREAM_LINE)
draw.line([pt(*p) for p in body_pts] + [pt(*body_pts[0])], fill=CREAM_LINE, width=lw, joint="curve")

# neckline band
draw.ellipse([pt(50 - 13, 60 - 6), pt(50 + 13, 60 + 6)], fill=HAIR)

# ears
for cx in (13, 87):
    draw.ellipse([pt(cx - 9, 76 - 9), pt(cx + 9, 76 + 9)], fill=CREAM, outline=CREAM_LINE, width=lw)

# hair buns (cheeks)
for cx in (37, 63):
    draw.ellipse([pt(cx - 8, 94 - 8), pt(cx + 8, 94 + 8)], fill=HAIR)

# head
draw.ellipse([pt(50 - 22, 37 - 22), pt(50 + 22, 37 + 22)], fill=CREAM, outline=CREAM_LINE, width=lw)

# hair bang
draw.polygon([pt(*p) for p in hair_pts], fill=HAIR)

# hair tip highlight
draw.ellipse([pt(84 - 6, 24 - 6), pt(84 + 6, 24 + 6)], fill=CREAM, outline=CREAM_LINE, width=lw)

# eyebrow
draw.line([pt(*p) for p in quad((35, 33), (50, 26), (65, 33))], fill=HAIR, width=max(2, int(3 * s)), joint="curve")

# eyes
draw.ellipse([pt(42 - 3.3, 40 - 3.3), pt(42 + 3.3, 40 + 3.3)], fill=BROWN)
draw.ellipse([pt(58 - 3.3, 40 - 3.3), pt(58 + 3.3, 40 + 3.3)], fill=BROWN)

# mouth
draw.line([pt(*p) for p in quad((44, 48), (50, 52), (56, 48))], fill=MOUTH, width=max(2, int(2 * s)), joint="curve")

# blush
draw.ellipse([pt(33 - 4, 45 - 2.5), pt(33 + 4, 45 + 2.5)], fill=BLUSH)
draw.ellipse([pt(67 - 4, 45 - 2.5), pt(67 + 4, 45 + 2.5)], fill=BLUSH)

sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
img.save("icon.ico", format="ICO", sizes=sizes)
img.resize((256, 256), Image.LANCZOS).save("icon.png")
print("wrote icon.ico")
