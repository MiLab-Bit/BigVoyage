#!/usr/bin/env python3
"""Produce contact / UV verification evidence from the saved scene."""
import json
import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

OUT = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else Path("/tmp")


def main():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    king = bpy.data.objects.get("King_Character")
    report = {"king": king.name if king else None, "contacts": []}

    if king:
        king_eval = king.evaluated_get(depsgraph)
        king_tree = BVHTree.FromObject(king_eval, depsgraph)
        for ob in bpy.data.objects:
            if ob.type != "MESH" or ob == king:
                continue
            if not (ob.name.startswith("KingWall") or ob.name.startswith("KingArch")):
                continue
            ob_eval = ob.evaluated_get(depsgraph)
            tree = BVHTree.FromObject(ob_eval, depsgraph)
            pairs = tree.overlap(king_tree)
            if pairs:
                report["contacts"].append({
                    "object": ob.name,
                    "overlapping_face_pairs": len(pairs),
                })
        report["contacts"].sort(key=lambda x: -x["overlapping_face_pairs"])
        report["total_overlap_pairs"] = sum(c["overlapping_face_pairs"] for c in report["contacts"])

    # UV audit across every mesh in the level scene
    missing = []
    no_active = []
    uv_objects = 0
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if not ob.data.uv_layers:
            missing.append(ob.name)
        elif not ob.data.uv_layers.active:
            no_active.append(ob.name)
        else:
            uv_objects += 1
    report["uv_audit"] = {
        "mesh_objects_with_uv": uv_objects,
        "missing_uv": missing[:50],
        "missing_uv_count": len(missing),
        "no_active_uv_count": len(no_active),
    }
    if king and king.data.uv_layers.active:
        uv = king.data.uv_layers.active
        us = [d.uv.x for d in uv.data]
        vs = [d.uv.y for d in uv.data]
        report["king_uv"] = {
            "layer": uv.name,
            "bounds": [round(min(us), 5), round(min(vs), 5),
                       round(max(us), 5), round(max(vs), 5)],
            "loops": len(uv.data),
        }

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "geometry_verification.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False)[:4000])
    print("wrote", path)


if __name__ == "__main__":
    main()
