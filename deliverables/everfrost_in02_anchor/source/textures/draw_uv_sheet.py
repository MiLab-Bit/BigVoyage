#!/usr/bin/env python3
"""Draw a UV inspection sheet from exported UV edge JSON."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def main(src: Path, dst: Path, title: str):
    data = json.loads(src.read_text())
    S = 2048
    margin = 90
    img = Image.new("RGB", (S, S + 140), (12, 22, 29))
    d = ImageDraw.Draw(img)
    font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    try:
        f_title = ImageFont.truetype(font_path, 42, index=2)
        f_small = ImageFont.truetype(font_path, 24, index=2)
    except Exception:
        f_title = ImageFont.load_default()
        f_small = ImageFont.load_default()
    d.text((60, 28), title, font=f_title, fill=(220, 238, 245))
    d.text((60, 82), f"{data['object']} · UV layer {data['uv_layer']} · "
                     f"{data['vertices']} verts / {data['polygons']} tris",
           font=f_small, fill=(125, 170, 188))
    box = [margin, 150, S - margin, S - 40]
    d.rectangle(box, outline=(60, 95, 110), width=2)
    size = box[2] - box[0]
    for a, b in data["edges"]:
        x1 = box[0] + a[0] * size
        y1 = box[3] - a[1] * size
        x2 = box[0] + b[0] * size
        y2 = box[3] - b[1] * size
        d.line([(x1, y1), (x2, y2)], fill=(104, 206, 226, 190), width=1)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)
    print("saved", dst)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
