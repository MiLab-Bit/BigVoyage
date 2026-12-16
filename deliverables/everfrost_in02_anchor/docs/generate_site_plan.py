#!/usr/bin/env python3
"""Generate a dimensioned site plan from the actual build coordinates."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
W, H = 1800, 1600

# world bounds shown
XMIN, XMAX = -125, 215
YMIN, YMAX = -155, 125
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 150, 70, 150, 110
scale = min((W - MARGIN_L - MARGIN_R) / (XMAX - XMIN),
            (H - MARGIN_T - MARGIN_B) / (YMAX - YMIN))


def px(x, y):
    return (MARGIN_L + (x - XMIN) * scale,
            H - MARGIN_B - (y - YMIN) * scale)


def rect(draw, x0, y0, x1, y1, **kw):
    p0 = px(x0, y0)
    p1 = px(x1, y1)
    draw.rectangle([min(p0[0], p1[0]), min(p0[1], p1[1]),
                    max(p0[0], p1[0]), max(p0[1], p1[1])], **kw)


def line(draw, pts, **kw):
    draw.line([px(x, y) for x, y in pts], **kw)


def circle(draw, x, y, r, **kw):
    cx, cy = px(x, y)
    rr = r * scale
    draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], **kw)


font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
F_TITLE = ImageFont.truetype(font_path, 46, index=2)
F_SUB = ImageFont.truetype(font_path, 23, index=2)
F_LABEL = ImageFont.truetype(font_path, 26, index=2)
F_SMALL = ImageFont.truetype(font_path, 20, index=2)
F_TINY = ImageFont.truetype(font_path, 17, index=2)

img = Image.new("RGB", (W, H), (10, 20, 27))
d = ImageDraw.Draw(img, "RGBA")

# grid
for x in range(-120, 220, 20):
    line(d, [(x, YMIN), (x, YMAX)], fill=(70, 105, 120, 45), width=1)
    if x % 40 == 0:
        p = px(x, YMIN)
        d.text((p[0] - 12, p[1] + 12), str(x), font=F_TINY, fill=(110, 145, 158))
for y in range(-140, 130, 20):
    line(d, [(XMIN, y), (XMAX, y)], fill=(70, 105, 120, 45), width=1)
    if y % 40 == 0:
        p = px(XMIN, y)
        d.text((p[0] - 48, p[1] - 8), str(y), font=F_TINY, fill=(110, 145, 158))

# title
d.text((MARGIN_L, 42), "永冻城 · 总平面与中央轴线", font=F_TITLE, fill=(226, 240, 246))
d.text((MARGIN_L, 102), "YONGDONG / G12 · 1 unit = 1 m · 北向上（+Y） · 依据实际场景坐标绘制",
       font=F_SUB, fill=(137, 174, 190))

# zone fills
rect(d, -82, -112, 82, -66, fill=(198, 166, 102, 28))          # gate district
rect(d, -14, -96, 14, -20, fill=(86, 183, 204, 38))            # main axis
circle(d, 0, 14, 38, fill=(137, 128, 214, 30))                 # sanctuary
rect(d, -82, -100, 82, 96, outline=(125, 163, 178, 90), width=2)
rect(d, 88, -92, 205, 98, fill=(54, 126, 150, 45))             # harbour

# outer defense / moat
rect(d, -104, -128, 104, -112, fill=(50, 112, 134, 80), outline=(110, 175, 194, 160), width=2)
line(d, [(-108, -137), (-19, -137)], fill=(150, 183, 195, 220), width=7)
line(d, [(19, -137), (108, -137)], fill=(150, 183, 195, 220), width=7)
for sx in (-62, 62):
    circle(d, sx, -137, 5.2, fill=(30, 52, 64, 230), outline=(160, 195, 205, 230), width=3)

# house footprints (matches build_gate_district)
house_specs = [
    (-38, -79, 18, 25), (38, -79, 18, 25),
    (-28, -55, 12, 16), (28, -55, 12, 16),
    (-29, -34, 11, 14), (29, -34, 11, 14),
    (-53, -71, 13, 18), (-66, -55, 11, 15), (-49, -40, 12, 16),
    (-65, -22, 14, 18), (-48, -7, 10, 14), (-67, 10, 12, 16),
    (-47, 47, 11, 15), (51, -72, 13, 18), (65, -54, 11, 15),
    (49, -38, 12, 17), (65, -19, 13, 17), (49, -3, 10, 14),
    (64, 16, 12, 16), (48, 38, 11, 15),
]
for hx, hy, hw, hd in house_specs:
    rect(d, hx - hw / 2, hy - hd / 2, hx + hw / 2, hy + hd / 2,
         fill=(28, 47, 58, 210), outline=(118, 157, 172, 200), width=2)

# city walls (thick)
for a, b in [((-82, -100), (-26, -100)), ((26, -100), (82, -100)),
             ((-82, -100), (-82, 96)), ((82, -100), (82, 96)),
             ((-82, 96), (-24, 96)), ((24, 96), (82, 96))]:
    line(d, [a, b], fill=(178, 205, 214, 255), width=10)
# north king wall / niche
rect(d, -24, 90, 24, 102, fill=(150, 180, 193, 255), outline=(220, 238, 244, 255), width=3)
# towers
for x, y, r in [(-82, -100, 8), (82, -100, 8), (-82, 96, 8.5), (82, 96, 8.5),
                (-82, -25, 6.5), (82, -25, 6.5), (-82, 45, 6.5), (82, 45, 6.5),
                (-20.5, -100, 8), (20.5, -100, 8)]:
    circle(d, x, y, r, fill=(35, 58, 70, 255), outline=(190, 216, 224, 255), width=4)
    circle(d, x, y, r * 0.35, fill=(120, 196, 214, 200))

# gate opening + portcullis + drawbridge
rect(d, -7, -105, 7, -95, fill=(10, 20, 27, 255))
for x in [i * 1.0 - 6 for i in range(13)]:
    line(d, [(x, -104), (x, -96)], fill=(150, 175, 184, 255), width=2)
rect(d, -6.6, -125, 6.6, -104, fill=(116, 91, 63, 230), outline=(201, 174, 128, 255), width=2)
for y in range(-123, -104, 2):
    line(d, [(-6.6, y), (6.6, y)], fill=(60, 48, 37, 220), width=2)

# main street and axis
rect(d, -11, -96, 11, -24, fill=(86, 111, 122, 180), outline=(140, 180, 193, 180), width=2)
rect(d, -1.3, -96, 1.3, -24, fill=(37, 57, 67, 230))
for y in range(-84, -25, 20):
    for sx in (-14.2, 14.2):
        circle(d, sx, y, 1.4, fill=(185, 213, 221, 230))
# dashed axis
for y in range(-145, 112, 10):
    line(d, [(0, y), (0, y + 5)], fill=(111, 220, 239, 230), width=3)
# north arrow
ax, ay = px(0, 116)
d.polygon([(ax, ay - 28), (ax - 11, ay + 4), (ax + 11, ay + 4)], fill=(151, 231, 244))
d.text((ax + 18, ay - 24), "N", font=F_LABEL, fill=(190, 238, 246))

# sanctuary
for r, w, col in [(38, 6, (177, 204, 214, 255)), (35, 3, (130, 165, 180, 220)),
                  (32, 3, (130, 165, 180, 220)), (30.5, 3, (103, 219, 238, 230)),
                  (7.4, 3, (103, 219, 238, 200))]:
    cx, cy = px(0, 14)
    rr = r * scale
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=w)
for i in range(12):
    a = math.tau * i / 12 + math.pi / 12
    x, y = math.cos(a) * 29, 14 + math.sin(a) * 29
    circle(d, x, y, 1.8, fill=(205, 228, 235, 255))
circle(d, 0, 14, 5.2, fill=(48, 77, 88, 255), outline=(150, 230, 242, 255), width=3)
# altar crystal marker
pts = [px(0, 22), px(-2.2, 13), px(0, 8), px(2.2, 13)]
d.polygon(pts, fill=(139, 229, 244, 230))

# king marker (seated figure glyph) at north wall
kx, ky = px(0, 84)
d.rounded_rectangle([kx - 20, ky - 16, kx + 20, ky + 22], radius=8,
                    fill=(8, 18, 24, 230), outline=(126, 226, 241, 255), width=3)
d.text((kx - 13, ky - 12), "王", font=F_LABEL, fill=(190, 242, 250))

# crystal spires
for cx, cy in [(-55, 28), (-63, 58), (58, 62)]:
    for k, (dx, dy, h) in enumerate([(0, 0, 9), (-4, 2, 6), (4, -1, 5)]):
        x, y = cx + dx, cy + dy
        p0 = px(x - 1.6, y)
        p1 = px(x + 1.6, y)
        p2 = px(x, y + h)
        d.polygon([p0, p1, p2], fill=(137, 221, 238, 210), outline=(210, 245, 250, 255))

# harbour docks + ships
rect(d, 90, -36, 106, 48, fill=(111, 88, 62, 230), outline=(190, 163, 120, 220), width=2)
for y in range(-34, 48, 4):
    line(d, [(90, y), (106, y)], fill=(58, 47, 37, 220), width=2)
for sx, sy, ang in [(128, -24, 0.32), (143, 36, -0.55), (108, 60, 0.12)]:
    cx, cy = px(sx, sy)
    L, Wd = 30 * scale * 0.5, 5 * scale * 0.5
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for lx, ly in [(-Wd, -L * 0.7), (0, -L), (Wd, -L * 0.7),
                   (Wd, L * 0.65), (0, L), (-Wd, L * 0.65)]:
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    d.polygon(pts, fill=(74, 58, 42, 240), outline=(185, 158, 115, 230))
    # mast
    mx, my = px(sx, sy)
    d.line([(mx, my), (mx + 18, my - 38)], fill=(200, 180, 140, 220), width=3)

# zone labels with leader lines
def label(text, x, y, tx, ty, color=(219, 237, 243)):
    p = px(x, y)
    q = px(tx, ty)
    d.line([p, q], fill=(120, 166, 183, 170), width=2)
    d.rounded_rectangle([q[0] - 8, q[1] - 18, q[0] + 12 + d.textlength(text, font=F_LABEL),
                         q[1] + 18], radius=6, fill=(8, 19, 26, 210))
    d.text((q[0], q[1] - 16), text, font=F_LABEL, fill=color)


label("① 城门区", -20, -92, -112, -82)
label("② 主街 / 中央轴线", 0, -55, 24, -58)
label("③ 环形圣所", 24, 20, 48, 18)
label("④ 外围防御结构", -82, 45, -118, 52)
label("⑤ 冻结航道 / 冰港", 145, 3, 120, 100)
label("霜铁之王 · 半嵌北墙", 0, 88, 32, 86, color=(146, 231, 245))
label("冰晶尖塔群", -55, 32, -105, 12)
label("寒铁闸门 + 吊桥", 0, -104, 26, -122)

# dimension: wall width
y_dim = -148
line(d, [(-82, y_dim), (82, y_dim)], fill=(160, 195, 207, 220), width=2)
for x in (-82, 82):
    line(d, [(x, y_dim - 3), (x, y_dim + 3)], fill=(160, 195, 207, 220), width=2)
p = px(0, y_dim)
d.text((p[0] - 55, p[1] - 30), "城墙东西宽 164 m", font=F_SMALL, fill=(178, 208, 219))
# dimension: axis length
x_dim = 112
line(d, [(x_dim, -100), (x_dim, 96)], fill=(160, 195, 207, 200), width=2)
for y in (-100, 96):
    line(d, [(x_dim - 3, y), (x_dim + 3, y)], fill=(160, 195, 207, 200), width=2)
p = px(x_dim, 0)
d.text((p[0] + 10, p[1] - 10), "南北主墙距 196 m", font=F_SMALL, fill=(178, 208, 219))

# legend / metrics panel
panel_x, panel_y = MARGIN_L, H - 92
d.rounded_rectangle([panel_x - 20, panel_y - 20, W - 70, H - 30], radius=10,
                    fill=(12, 27, 35, 230), outline=(72, 112, 128, 160), width=2)
d.text((panel_x, panel_y - 12),
       "轴线：南门吊桥 → 寒铁闸门 → 主街 → 环形圣所 → 霜铁之王（北墙）   |   圣所直径 76 m · 王像坐高约 31 m · 主墙高 16 m",
       font=F_SMALL, fill=(184, 211, 221))
d.text((panel_x, panel_y + 18),
       "IN-02 标志结构 5/5：冰砌主城墙与城门 · 寒铁闸门/吊桥 · 冰晶尖塔群 · 环形圣所 · 冻结航道/冰港",
       font=F_SMALL, fill=(128, 220, 236))

img.save(OUT / "yongdong_site_plan.png")
print("saved", OUT / "yongdong_site_plan.png")

# machine-readable plan coordinates
import json
plan = {
    "units": "meters",
    "north": "+Y",
    "axis": {"x": 0, "start_y": -137, "gate_y": -100, "street_end_y": -24,
             "sanctuary_center_y": 14, "king_y": 84, "north_wall_y": 96},
    "walls": {"x_min": -82, "x_max": 82, "y_min": -100, "y_max": 96,
              "height": 16, "thickness": 7, "gate_opening_width": 14},
    "zones": {
        "gate_district": {"x": [-82, 82], "y": [-112, -66]},
        "main_street": {"x": [-11, 11], "y": [-96, -24]},
        "sanctuary": {"center": [0, 14], "radius": 38},
        "outer_defense": {"perimeter": [(-82, -100), (82, -100), (82, 96), (-82, 96)],
                          "outer_breastwork_y": -137, "moat_y": [-128, -112]},
        "frozen_harbor": {"x": [88, 205], "y": [-92, 98]},
    },
    "landmarks": {
        "gatehouse": [0, -100],
        "portcullis": [0, -104],
        "drawbridge": [0, -114],
        "sanctuary": [0, 14],
        "king_wall_fusion": [0, 96],
        "crystal_clusters": [[-55, 28], [-63, 58], [58, 62]],
        "shipwrecks": [[128, -24], [143, 36], [108, 60]],
    },
}
(OUT / "site_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2))
print("saved site_plan.json")
