#!/usr/bin/env python3
"""Extract UV edge data from a saved Blender scene for inspection sheets.

Run:
  blender -b yongdong_v5.blend -P export_uv_data.py -- --object King_Character \
      --out ../../artifacts/uv/king_uv_edges.json
"""
import argparse
import json
import sys
from pathlib import Path

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--object", default="King_Character")
    ap.add_argument("--out", required=True)
    return ap.parse_args(argv)


def main():
    args = parse_args()
    ob = bpy.data.objects.get(args.object)
    if ob is None:
        # fall back to first mesh with an atlas tag
        for candidate in bpy.data.objects:
            if candidate.type == "MESH" and candidate.get("king_atlas"):
                ob = candidate
                break
    if ob is None or ob.type != "MESH":
        raise SystemExit("object not found: " + args.object)
    if not ob.data.uv_layers:
        raise SystemExit("object has no UV layers")
    uv = ob.data.uv_layers.active
    edges = set()
    for poly in ob.data.polygons:
        loops = list(poly.loop_indices)
        for i in range(len(loops)):
            a = uv.data[loops[i]].uv
            b = uv.data[loops[(i + 1) % len(loops)]].uv
            pa = (round(float(a.x), 6), round(float(a.y), 6))
            pb = (round(float(b.x), 6), round(float(b.y), 6))
            if pa == pb:
                continue
            key = tuple(sorted((pa, pb)))
            edges.add(key)
    data = {
        "object": ob.name,
        "uv_layer": uv.name,
        "vertices": len(ob.data.vertices),
        "polygons": len(ob.data.polygons),
        "edges": [[list(a), list(b)] for a, b in edges],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data))
    print("wrote", out, "edges", len(edges))


if __name__ == "__main__":
    main()
