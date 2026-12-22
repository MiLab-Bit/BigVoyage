#!/usr/bin/env python3
"""Build Yongdong (永冻城) and the Frost Iron King (霜铁之王).

Run:
  blender -b --factory-startup -P build_yongdong.py -- --version v1

Outputs:
  godot/assets/models/yongdong_city.glb          (merged runtime level)
  godot/assets/models/king_wall_fusion.glb       (hero joint asset)
  godot/assets/models/king_character.glb         (character only, local space)
  godot/assets/models/kit_*.glb                  (reusable modules)
  source/blender/yongdong.blend            (inspectable scene)
  artifacts/asset_stats.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_helpers import (  # noqa: E402
    ROOT, TEX, add_bevel, apply_modifier, attach, box, crystal, cylinder,
    empty_root, export_glb, finalize_uvs, get_collection, ico, join_mesh_objects,
    limb, loft, mesh_obj, move_to_collection, oriented_box, pbr_material,
    plane, ring_plane, tube_curve, clear_scene, triangulate_meshes,
)

# ---------------------------------------------------------------------------
# palette / constants
# ---------------------------------------------------------------------------

CITY_Y = 0.0
WALL_H = 16.0
WALL_T = 7.0
GATE_Y = -100.0
NORTH_Y = 96.0
SANCT_Y = 14.0

COL_TERRAIN = get_collection("00_Terrain")
COL_WALLS = get_collection("01_CityWalls")
COL_GATE = get_collection("02_GateDistrict")
COL_STREET = get_collection("03_MainAxis")
COL_SANCT = get_collection("04_Sanctuary")
COL_CRYSTAL = get_collection("05_CrystalSpires")
COL_KING = get_collection("06_FrostIronKing")
COL_HARBOR = get_collection("07_FrozenHarbor")
COL_PROPS = get_collection("08_EnvironmentProps")
COL_SNOW = get_collection("09_SnowAndCracks")
COL_DISTANT = get_collection("10_DistantLandscape")

RND = random.Random(20261213)


def vhash(ix, iy, seed=0):
    n = math.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453123
    return n - math.floor(n)


def vnoise(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3 - 2 * fx)
    uy = fy * fy * (3 - 2 * fy)
    a = vhash(ix, iy, seed)
    b = vhash(ix + 1, iy, seed)
    c = vhash(ix, iy + 1, seed)
    d = vhash(ix + 1, iy + 1, seed)
    return ((a * (1 - ux) + b * ux) * (1 - uy)
            + (c * (1 - ux) + d * ux) * uy)


def fbm2(x, y, octaves=4, seed=0):
    amp = 0.5
    total = 0.0
    norm = 0.0
    for i in range(octaves):
        total += vnoise(x, y, seed + i * 17) * amp
        norm += amp
        x *= 2.03
        y *= 2.03
        amp *= 0.5
    return total / norm


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(b - a, 1e-6)))
    return t * t * (3 - 2 * t)


def rect_mask(x, y, x0, x1, y0, y1, soft=6.0):
    """1 inside rectangle, 0 outside with smooth border."""
    dx = max(x0 - x, x - x1, 0.0)
    dy = max(y0 - y, y - y1, 0.0)
    d = math.sqrt(dx * dx + dy * dy)
    return 1.0 - smoothstep(0.0, soft, d)


# ---------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------

def build_materials():
    mats = {}
    mats["ice_brick"] = pbr_material(
        "M_IceBrick", "ice_bricks", base_color=(0.43, 0.56, 0.64, 1),
        metallic=0.05, roughness=0.55, normal_strength=0.75)
    mats["iron"] = pbr_material(
        "M_ColdIron", "cold_iron", base_color=(0.58, 0.66, 0.72, 1),
        metallic=0.85, roughness=0.42, normal_strength=0.8)
    mats["iron_dark"] = pbr_material(
        "M_DarkIron", "cold_iron", base_color=(0.28, 0.35, 0.41, 1),
        metallic=0.82, roughness=0.52, normal_strength=0.7)
    mats["king_iron"] = pbr_material(
        "M_KingArmor", "armor_plates", base_color=(0.68, 0.76, 0.82, 1),
        metallic=0.72, roughness=0.42, normal_strength=0.6,
        roughness_factor=0.95)
    mats["king_dark"] = pbr_material(
        "M_KingArmorDark", "armor_plates", base_color=(0.32, 0.42, 0.49, 1),
        metallic=0.68, roughness=0.5, normal_strength=0.55,
        roughness_factor=1.0)
    mats["paving"] = pbr_material(
        "M_Paving", "paving_stone", base_color=(0.38, 0.49, 0.55, 1),
        metallic=0.03, roughness=0.78, normal_strength=0.7)
    mats["snow"] = pbr_material(
        "M_Snow", "snow", base_color=(0.44, 0.55, 0.63, 1),
        metallic=0.0, roughness=0.94, normal_strength=0.38)
    mats["sea_ice"] = pbr_material(
        "M_HarborIce", "harbor_ice", base_color=(0.62, 0.78, 0.85, 1),
        metallic=0.01, roughness=0.38, normal_strength=0.28,
        roughness_factor=1.25)
    mats["ice"] = pbr_material(
        "M_CrystalIce", None, base_color=(0.40, 0.70, 0.82, 1),
        metallic=0.08, roughness=0.16,
        emission=(0.055, 0.22, 0.29), emission_strength=0.55)
    mats["ice_dark"] = pbr_material(
        "M_FaceIce", None, base_color=(0.022, 0.065, 0.095, 1),
        metallic=0.18, roughness=0.34)
    mats["wood"] = pbr_material(
        "M_FrozenWood", "frozen_wood", base_color=(0.42, 0.38, 0.34, 1),
        metallic=0.0, roughness=0.8, normal_strength=0.8)
    mats["banner"] = pbr_material(
        "M_Banner", "banner", base_color=(0.65, 0.75, 0.80, 1),
        metallic=0.0, roughness=0.94, normal_strength=0.5,
        double_sided=True)
    mats["oath"] = pbr_material(
        "M_OathBand", "oath_band", base_color=(0.55, 0.65, 0.70, 1),
        metallic=0.35, roughness=0.6, normal_strength=0.4)
    mats["rune"] = pbr_material(
        "M_RuneRing", "rune_ring", base_color=(0.42, 0.57, 0.65, 1),
        metallic=0.25, roughness=0.6, normal_strength=0.4,
        emission=(0.25, 0.75, 0.9), emission_strength=6.0)
    mats["contact"] = pbr_material(
        "M_ContactCrevice", None, base_color=(0.018, 0.028, 0.036, 1),
        metallic=0.05, roughness=0.98)
    mats["crack"] = pbr_material(
        "M_IceCrack", "glacier_ice", base_color=(0.055, 0.16, 0.22, 1),
        metallic=0.05, roughness=0.28, normal_strength=0.3)
    mats["crack_glow"] = pbr_material(
        "M_RuneGlow", None, base_color=(0.12, 0.55, 0.68, 1),
        metallic=0.0, roughness=0.3,
        emission=(0.18, 0.72, 0.9), emission_strength=2.8)
    mats["rope"] = pbr_material(
        "M_Rope", None, base_color=(0.16, 0.15, 0.14, 1),
        metallic=0.0, roughness=0.95)
    mats["mountain"] = pbr_material(
        "M_DistantIce", "glacier_ice", base_color=(0.48, 0.63, 0.72, 1),
        metallic=0.0, roughness=0.55, normal_strength=0.4)
    return mats


# ---------------------------------------------------------------------------
# terrain
# ---------------------------------------------------------------------------

def terrain_height(x, y):
    # gentle snow plain
    n = fbm2(x * 0.018, y * 0.018, 4, 3)
    h = -0.55 + n * 1.4

    # city plateau: flat
    city = rect_mask(x, y, -96, 96, -114, 110, soft=14)
    h = h * (1 - city) + (-0.28) * city

    # moat trench south of gate
    moat = rect_mask(x, y, -104, 104, -128, -112, soft=4)
    h = h * (1 - moat) + (-2.35) * moat

    # eastern harbour basin
    harbor = rect_mask(x, y, 86, 205, -92, 98, soft=10)
    h = h * (1 - harbor) + (-2.55) * harbor

    # distant ridges rise toward the island rim
    r = math.sqrt((x / 1.15) ** 2 + (y / 1.25) ** 2)
    ridge = smoothstep(130, 235, r) * (6.0 + 15.0 * fbm2(x * 0.012, y * 0.012, 5, 9))
    h += ridge
    # fall into the frozen sea at the outer edge
    h -= smoothstep(235, 330, r) * 22.0
    return h


def build_terrain(m):
    nx, ny = 121, 131
    xmin, xmax = -260, 260
    ymin, ymax = -280, 280
    verts = []
    uvs = []
    for j in range(ny):
        y = ymin + (ymax - ymin) * j / (ny - 1)
        for i in range(nx):
            x = xmin + (xmax - xmin) * i / (nx - 1)
            z = terrain_height(x, y)
            verts.append((x, y, z))
            uvs.append((x / 11.0, y / 11.0))
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            b = a + 1
            c = a + nx + 1
            d = a + nx
            faces.append((a, b, c, d))
    ob = mesh_obj("Terrain_SnowIsland", verts, faces, m["snow"],
                  col=COL_TERRAIN, smooth=False, uv_mode="custom")
    uv = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uv.data[li].uv = uvs[vi]

    # city foundation: ice-brick plinth, top at z=0
    box("City_Foundation", (0, -2, -0.75), (180, 216, 1.5),
        m["ice_brick"], bevel=0.25, col=COL_TERRAIN)
    # compacted snow courtyard inside the walls
    plane("Courtyard_Snow", (0, -2, 0.012), 168, 196, m["snow"],
          col=COL_TERRAIN, uv=(15, 18))

    # frozen sea plain
    plane("FrozenSea", (0, 0, -3.35), 1800, 1800, m["sea_ice"],
          col=COL_TERRAIN, uv=(120, 120))

    # moat ice
    plane("Moat_Ice", (0, -120, -1.72), 208, 16, m["sea_ice"],
          col=COL_TERRAIN, uv=(10, 1.0))
    # harbour ice sheet
    plane("Harbour_Ice", (145, 3, -1.55), 122, 190, m["sea_ice"],
          col=COL_HARBOR, uv=(6, 9))

    # broken ice floes around the coast
    for i in range(46):
        a = RND.uniform(0, math.tau)
        r = RND.uniform(118, 230)
        x, y = math.cos(a) * r * 1.1, math.sin(a) * r * 1.15
        if 80 < x < 200 and -100 < y < 110:
            continue
        z = max(terrain_height(x, y) + 0.1, -2.9)
        sc = RND.uniform(2.5, 9.0)
        floe = ico("IceFloe_%02d" % i, (x, y, z),
                   (sc, sc * RND.uniform(0.55, 1.2), RND.uniform(0.25, 0.7)),
                   m["sea_ice"], subdivisions=1, col=COL_TERRAIN, noise=0.22,
                   seed=100 + i)
        floe.rotation_euler.z = RND.uniform(0, math.tau)


# ---------------------------------------------------------------------------
# walls / towers / gate
# ---------------------------------------------------------------------------

def wall_segment(name, p1, p2, m, height=WALL_H, thickness=WALL_T,
                 col=COL_WALLS, outward=None, crenels=True, buttresses=True,
                 oath=True):
    p1, p2 = Vector((p1[0], p1[1], 0)), Vector((p2[0], p2[1], 0))
    delta = p2 - p1
    length = delta.length
    tangent = delta.normalized()
    mid = (p1 + p2) * 0.5
    angle = math.atan2(delta.y, delta.x)
    if outward is None:
        outward = Vector((mid.x, mid.y - 10.0, 0)).normalized()
    else:
        outward = Vector((outward[0], outward[1], 0)).normalized()

    objs = []
    core = box(name + "_Core", (mid.x, mid.y, height / 2),
               (length, thickness, height), m["ice_brick"], bevel=0.16,
               rot=(0, 0, angle), col=col)
    objs.append(core)

    # snowy walkway cap
    cap = box(name + "_WalkSnow", (mid.x, mid.y, height + 0.12),
              (length + 0.2, thickness + 0.25, 0.42), m["snow"],
              bevel=0.18, rot=(0, 0, angle), col=col)
    objs.append(cap)

    if crenels:
        n = max(2, int(length / 3.4))
        for i in range(n):
            t = -length / 2 + (i + 0.5) * length / n
            pos = mid + tangent * t + outward * (thickness / 2 - 0.85)
            mer = box(name + "_Merlon_%02d" % i,
                      (pos.x, pos.y, height + 1.25),
                      (1.65, 1.7, 2.3), m["ice_brick"], bevel=0.08,
                      rot=(0, 0, angle), col=col)
            objs.append(mer)
            snowcap = box(name + "_MerlonSnow_%02d" % i,
                          (pos.x, pos.y, height + 2.46),
                          (1.72, 1.78, 0.24), m["snow"], bevel=0.10,
                          rot=(0, 0, angle), col=COL_SNOW)
            objs.append(snowcap)

    if buttresses and length > 14:
        n = max(1, int(length / 24))
        for i in range(n):
            t = -length / 2 + (i + 1) * length / (n + 1)
            pos = mid + tangent * t + outward * (thickness / 2 + 1.15)
            bh = height * RND.uniform(0.72, 0.88)
            but = box(name + "_Buttress_%02d" % i,
                      (pos.x, pos.y, bh / 2),
                      (3.4, 3.8, bh), m["ice_brick"], bevel=0.14,
                      rot=(0, 0, angle), col=col)
            objs.append(but)
            cap2 = box(name + "_ButtressCap_%02d" % i,
                       (pos.x, pos.y, bh + 0.18),
                       (3.6, 4.0, 0.4), m["snow"], bevel=0.12,
                       rot=(0, 0, angle), col=COL_SNOW)
            objs.append(cap2)

    # arrow slits on the outer face
    nslits = max(1, int(length / 12))
    for i in range(nslits):
        t = -length / 2 + (i + 0.5) * length / nslits
        pos = mid + tangent * t + outward * (thickness / 2 + 0.035)
        slit = box(name + "_ArrowSlit_%02d" % i,
                   (pos.x, pos.y, height * 0.55),
                   (0.55, 0.10, 2.3), m["contact"], bevel=0.04,
                   rot=(0, 0, angle), col=col)
        objs.append(slit)

    if oath and length > 10:
        pos = mid + outward * (thickness / 2 + 0.08)
        band = box(name + "_OathBand",
                   (pos.x, pos.y, 4.6),
                   (length - 1.0, 0.10, 1.05), m["oath"], bevel=0.02,
                   rot=(0, 0, angle), col=col)
        objs.append(band)

    # snow drifted against the outer base
    for i in range(max(1, int(length / 30))):
        t = RND.uniform(-length * 0.42, length * 0.42)
        pos = mid + tangent * t + outward * (thickness / 2 + RND.uniform(0.8, 2.4))
        sc = RND.uniform(2.0, 4.2)
        drift = ico(name + "_SnowDrift_%02d" % i,
                    (pos.x, pos.y, 0.35),
                    (sc, sc * 0.75, RND.uniform(0.7, 1.4)),
                    m["snow"], subdivisions=2, col=COL_SNOW, noise=0.18,
                    seed=RND.randint(0, 9999))
        drift.rotation_euler.z = angle
        objs.append(drift)
    return objs


def tower(name, x, y, m, radius=7.0, height=26.0, col=COL_WALLS,
          crystal_top=True, seed=0):
    objs = []
    base_h = 3.2
    objs.append(cylinder(name + "_Base", (x, y, base_h / 2), radius * 1.18,
                         base_h, m["ice_brick"], vertices=12, bevel=0.18, col=col))
    shaft_h = height - base_h
    objs.append(cylinder(name + "_Shaft", (x, y, base_h + shaft_h / 2),
                         radius, shaft_h, m["ice_brick"], vertices=12,
                         bevel=0.12, col=col))
    for z in (base_h + 0.5, height - 2.2):
        objs.append(cylinder(name + "_Band_%05.1f" % z, (x, y, z),
                             radius * 1.07, 1.1, m["iron_dark"],
                             vertices=12, bevel=0.06, col=col))
    # top fighting platform
    objs.append(cylinder(name + "_TopFloor", (x, y, height + 0.25),
                         radius * 1.06, 0.8, m["ice_brick"], vertices=12,
                         bevel=0.10, col=col))
    n = 12
    for i in range(n):
        a = math.tau * i / n
        px, py = x + math.cos(a) * radius * 0.98, y + math.sin(a) * radius * 0.98
        mer = box(name + "_Merlon_%02d" % i, (px, py, height + 1.65),
                  (1.7, 1.25, 2.5), m["ice_brick"], bevel=0.07,
                  rot=(0, 0, a + math.pi / 2), col=col)
        objs.append(mer)
    # arrow slits
    for i in range(6):
        a = math.tau * i / 6
        px, py = x + math.cos(a) * (radius + 0.04), y + math.sin(a) * (radius + 0.04)
        slit = box(name + "_Slit_%02d" % i, (px, py, height * 0.58),
                   (0.5, 0.12, 2.6), m["contact"], bevel=0.03,
                   rot=(0, 0, a + math.pi / 2), col=col)
        objs.append(slit)
    if crystal_top:
        c = crystal(name + "_CrystalSpire", (x, y, height + 0.6),
                    radius * 0.24, radius * 1.55, m["ice"], vertices=6,
                    tilt=(0.03, 0.05, 0.0), col=COL_CRYSTAL, seed=seed)
        objs.append(c)
        for k in range(3):
            a = k * math.tau / 3 + seed
            c2 = crystal(name + "_CrystalSmall_%d" % k,
                         (x + math.cos(a) * radius * 0.42,
                          y + math.sin(a) * radius * 0.42, height + 0.5),
                         radius * 0.11, radius * 0.75, m["ice"], vertices=5,
                         tilt=(math.sin(a) * 0.25, math.cos(a) * 0.25, 0),
                         col=COL_CRYSTAL, seed=seed + k)
            objs.append(c2)
    return objs


def arch_cutter(name, width, spring_z, depth, y=0.0):
    r = width / 2
    profile = [(-r, 0.0), (r, 0.0), (r, spring_z)]
    steps = 24
    for i in range(1, steps + 1):
        a = math.pi * i / steps
        profile.append((math.cos(a) * r, spring_z + math.sin(a) * r))
    # profile ends at (-r, spring_z); close to (-r,0)
    n = len(profile)
    verts = []
    for yy in (-depth / 2, depth / 2):
        for x, z in profile:
            verts.append((x, y + yy, z))
    faces = []
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(n + i for i in range(n)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    ob = mesh_obj(name, verts, faces, None, col=COL_GATE)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def build_gatehouse(m, root):
    objs = []
    # central gate wall with a true arch opening
    core = box("Gate_Wall", (0, 0, 12), (52, 9, 24), m["ice_brick"],
               bevel=0, col=COL_GATE)
    cutter = arch_cutter("Gate_ArchCutter", width=14, spring_z=11.5, depth=13)
    mod = core.modifiers.new("ArchOpening", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    mod.solver = "EXACT"
    apply_modifier(core, mod)
    bpy.data.objects.remove(cutter, do_unlink=True)
    add_bevel(core, 0.12, 2)
    objs.append(core)

    # arch voussoirs
    r = 7.0
    spring = 11.5
    n = 15
    for i in range(n):
        theta = math.pi * (i + 0.5) / n
        x = math.cos(theta) * (r + 0.75)
        z = spring + math.sin(theta) * (r + 0.75)
        stone = box("Gate_ArchStone_%02d" % i, (x, -4.75, z),
                    (2.0, 1.5, 1.75), m["ice_brick"], bevel=0.08,
                    rot=(0, math.pi / 2 - theta, 0), col=COL_GATE)
        objs.append(stone)
    # jamb stones
    for side in (-1, 1):
        for j in range(6):
            z = 1.0 + j * 1.95
            stone = box("Gate_Jamb_%s_%02d" % (side, j),
                        (side * 7.55, -4.75, z), (1.7, 1.5, 1.8),
                        m["ice_brick"], bevel=0.07, col=COL_GATE)
            objs.append(stone)

    # gate towers
    for side in (-1, 1):
        objs += tower("GateTower_%s" % ("L" if side < 0 else "R"),
                      side * 20.5, 0.5, m, radius=8.0, height=31.0,
                      col=COL_GATE, crystal_top=True, seed=40 + side)

    # upper gate chamber and crenellated crown
    objs.append(box("Gate_Chamber", (0, 0.5, 27.0), (22, 10.5, 6.5),
                    m["ice_brick"], bevel=0.18, col=COL_GATE))
    objs.append(box("Gate_ChamberRoofSnow", (0, 0.5, 30.45), (22.6, 11.1, 0.5),
                    m["snow"], bevel=0.18, col=COL_SNOW))
    for i in range(7):
        x = -9 + i * 3
        objs.append(box("Gate_ChamberMerlon_%d" % i, (x, -4.6, 31.6),
                        (1.6, 1.4, 2.2), m["ice_brick"], bevel=0.07,
                        col=COL_GATE))
    # central crystal emblem, explicitly not a crown
    objs.append(crystal("Gate_CentralCrystal", (0, -4.8, 29.2),
                        1.5, 6.5, m["ice"], vertices=6,
                        tilt=(0.12, 0, 0), col=COL_CRYSTAL, seed=55))

    # portcullis, raised so the passage remains open
    bar_mat = m["iron_dark"]
    for i in range(15):
        x = -6.3 + i * 0.9
        bar = box("Portcullis_V_%02d" % i, (x, -3.6, 13.2),
                  (0.18, 0.22, 9.6), bar_mat, bevel=0.025, col=COL_GATE)
        objs.append(bar)
        spike = crystal("Portcullis_Spike_%02d" % i, (x, -3.6, 8.2),
                        0.16, 0.9, bar_mat, vertices=5,
                        tilt=(math.pi, 0, 0), col=COL_GATE, seed=i)
        objs.append(spike)
    for j, z in enumerate((9.0, 12.0, 15.0, 17.6)):
        objs.append(box("Portcullis_H_%d" % j, (0, -3.6, z),
                        (13.2, 0.28, 0.28), bar_mat, bevel=0.03,
                        col=COL_GATE))

    # drawbridge across the frozen moat (local y -4 .. -25)
    for i in range(18):
        y = -5.0 - i * 1.12
        plank = box("Drawbridge_Plank_%02d" % i, (0, y, 0.55),
                    (13.2, 1.02, 0.28), m["wood"], bevel=0.04,
                    col=COL_GATE)
        objs.append(plank)
    for x in (-5.2, 0, 5.2):
        objs.append(box("Drawbridge_IronBand_%s" % x, (x, -14.8, 0.74),
                        (0.35, 20.2, 0.12), m["iron_dark"], bevel=0.02,
                        col=COL_GATE))
    for side in (-1, 1):
        for i in range(5):
            y = -6.5 - i * 4.2
            objs.append(box("Bridge_Post_%s_%d" % (side, i),
                            (side * 6.9, y, 1.5), (0.35, 0.35, 2.0),
                            m["wood"], bevel=0.04, col=COL_GATE))
        # sagging chain from tower to bridge end
        pts = []
        for i in range(17):
            t = i / 16
            y = -4.5 - 19.5 * t
            z = 24.0 * (1 - t) + 1.2 * t - 5.0 * math.sin(math.pi * t)
            pts.append((side * 7.4, y, z))
        objs.append(tube_curve("Bridge_Chain_%s" % side, pts, 0.11,
                               m["iron_dark"], col=COL_GATE))

    attach(root, *objs)
    return objs


# ---------------------------------------------------------------------------
# main axis and sanctuary
# ---------------------------------------------------------------------------

def banner_mesh(name, x, y, z, width, height, m, col, facing=1.0, seed=0):
    rng = random.Random(seed)
    nx, ny = 8, 12
    verts = []
    uvs = []
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            u = i / nx
            px = (u - 0.5) * width
            # frozen folds
            py = math.sin(u * math.pi * 3.0 + v * 1.7) * 0.22 * (0.3 + v)
            pz = -v * height
            if j == ny:
                pz += rng.uniform(-0.55, 0.1)
            verts.append((px, py, pz))
            uvs.append((u, 1 - v))
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            b = a + 1
            c = a + nx + 2
            d = a + nx + 1
            faces.append((a, b, c, d))
    ob = mesh_obj(name, verts, faces, m["banner"], col=col, smooth=True,
                  uv_mode="custom")
    ob.location = (x, y, z)
    if facing < 0:
        ob.rotation_euler.z = math.pi
    uv = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uv.data[li].uv = uvs[vi]
    # modest thickness so silhouettes read
    sol = ob.modifiers.new("Frozen cloth thickness", "SOLIDIFY")
    sol.thickness = 0.045
    sol.offset = 0.0
    return ob


def build_main_axis(m):
    objs = []
    # paved processional street, from gate to sanctuary steps
    objs.append(box("MainStreet_Paving", (0, -50, 0.045), (22, 92, 0.12),
                    m["paving"], bevel=0.04, col=COL_STREET))
    # central oath inlay
    objs.append(box("MainAxis_OathInlay", (0, -49, 0.12), (2.6, 88, 0.08),
                    m["oath"], bevel=0.02, col=COL_STREET))
    # pale curb stones
    for side in (-1, 1):
        objs.append(box("Street_Curb_%s" % side, (side * 11.4, -50, 0.18),
                        (0.7, 92, 0.32), m["ice_brick"], bevel=0.08,
                        col=COL_STREET))
        # snow piled outside the cleared roadway
        for i in range(9):
            y = -88 + i * 10.0 + RND.uniform(-2, 2)
            sc = RND.uniform(1.6, 3.0)
            objs.append(ico("Street_Snowbank_%s_%d" % (side, i),
                            (side * RND.uniform(12.5, 15.0), y, 0.35),
                            (sc, sc * 1.5, RND.uniform(0.5, 0.9)),
                            m["snow"], subdivisions=2, col=COL_SNOW,
                            noise=0.18, seed=200 + i + (side > 0) * 20))

    # pairs of oath pillars and banners
    ys = [-84, -64, -44, -28]
    for idx, y in enumerate(ys):
        for side in (-1, 1):
            x = side * 14.2
            objs.append(cylinder("Axis_PillarBase_%d_%s" % (idx, side),
                                 (x, y, 0.5), 1.5, 1.0, m["ice_brick"],
                                 vertices=8, bevel=0.08, col=COL_STREET))
            h = 8.5 if idx % 2 == 0 else 6.5
            objs.append(cylinder("Axis_Pillar_%d_%s" % (idx, side),
                                 (x, y, 1.0 + h / 2), 0.85, h,
                                 m["ice_brick"], vertices=8, bevel=0.08,
                                 col=COL_STREET))
            objs.append(box("Axis_PillarCap_%d_%s" % (idx, side),
                            (x, y, h + 1.2), (2.2, 2.2, 0.8),
                            m["iron_dark"], bevel=0.08, col=COL_STREET))
            # banner pole and frozen banner facing the south gate
            objs.append(cylinder("Banner_Pole_%d_%s" % (idx, side),
                                 (x, y + 0.2, 6.0), 0.12, 12.0,
                                 m["iron_dark"], vertices=6, bevel=0.02,
                                 col=COL_PROPS))
            objs.append(box("Banner_Crossbar_%d_%s" % (idx, side),
                            (x - side * 1.7, y + 0.2, 11.4),
                            (3.8, 0.16, 0.16), m["iron_dark"], bevel=0.02,
                            col=COL_PROPS))
            objs.append(banner_mesh("TornBanner_%d_%s" % (idx, side),
                                     x - side * 1.7, y + 0.15, 11.2,
                                     3.1, 6.2, m, COL_PROPS,
                                     facing=1.0, seed=300 + idx * 2 + side))

    # broken barricade just inside the gate
    for side in (-1, 1):
        x = side * 8.8
        for k in range(3):
            p1 = (x + RND.uniform(-1, 1), -91 + k * 1.2, 0.3)
            p2 = (x + RND.uniform(-2, 2), -90 + k * 1.2, 2.6)
            objs.append(limb("Gate_BarricadeSpike_%s_%d" % (side, k),
                              p1, p2, 0.18, 0.06, m["wood"], vertices=6,
                              bevel=0.02, col=COL_PROPS))
    return objs


def gable_building(name, x, y, w, d, wall_h, roof_h, m, ruined=False):
    objs = []
    wall_mat = m["ice_brick"] if not ruined else m["paving"]
    objs.append(box(name + "_Walls", (x, y, wall_h / 2), (w, d, wall_h),
                    wall_mat, bevel=0.18, col=COL_PROPS))
    # gable roof prism (ridge along Y)
    verts = [
        (x - w / 2 - 0.5, y - d / 2 - 0.5, wall_h),
        (x + w / 2 + 0.5, y - d / 2 - 0.5, wall_h),
        (x, y - d / 2 - 0.5, wall_h + roof_h),
        (x - w / 2 - 0.5, y + d / 2 + 0.5, wall_h),
        (x + w / 2 + 0.5, y + d / 2 + 0.5, wall_h),
        (x, y + d / 2 + 0.5, wall_h + roof_h),
    ]
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    roof = mesh_obj(name + "_SnowRoof", verts, faces, m["snow"],
                    col=COL_PROPS, smooth=False)
    objs.append(roof)
    # dark timber gable ends and door
    for yy in (y - d / 2 - 0.56, y + d / 2 + 0.56):
        verts2 = [
            (x - w / 2 + 0.4, yy, wall_h),
            (x + w / 2 - 0.4, yy, wall_h),
            (x, yy, wall_h + roof_h - 0.35),
        ]
        gable = mesh_obj(name + "_Gable", verts2, [(0, 1, 2)], m["wood"],
                         col=COL_PROPS, smooth=False)
        objs.append(gable)
    # door faces south (-Y)
    objs.append(box(name + "_Door", (x, y - d / 2 - 0.06, 1.7),
                    (2.6, 0.14, 3.4), m["wood"], bevel=0.06, col=COL_PROPS))
    for side in (-1, 1):
        objs.append(box(name + "_Window_%s" % side,
                        (x + side * w * 0.28, y - d / 2 - 0.07, wall_h * 0.58),
                        (1.5, 0.12, 1.8), m["contact"], bevel=0.04,
                        col=COL_PROPS))
    # snow drift against the wall
    objs.append(ico(name + "_Drift", (x + w * 0.35, y - d / 2 - 1.5, 0.4),
                    (w * 0.32, 2.6, 1.1), m["snow"], subdivisions=2,
                    col=COL_SNOW, noise=0.18, seed=1600 + int(abs(x))))
    return objs


def build_gate_district(m):
    objs = []
    # two gate-side halls
    for side in (-1, 1):
        objs += gable_building("GateBarracks_%s" % side, side * 38, -79,
                               18, 25, 7.0, 4.6, m)
        objs += gable_building("StreetHouse_%s_A" % side, side * 28, -55,
                               12, 16, 5.2, 3.6, m, ruined=(side > 0))
        objs += gable_building("StreetHouse_%s_B" % side, side * 29, -34,
                               11, 14, 4.6, 3.2, m, ruined=(side < 0))
    # dense but low outer-ward housing, kept clear of the processional axis
    extra_houses = [
        (-53, -71, 13, 18, 5.6, 3.8, False),
        (-66, -55, 11, 15, 4.8, 3.2, True),
        (-49, -40, 12, 16, 5.0, 3.4, False),
        (-65, -22, 14, 18, 5.4, 3.6, True),
        (-48, -7, 10, 14, 4.4, 3.0, True),
        (-67, 10, 12, 16, 5.0, 3.2, False),
        (-47, 47, 11, 15, 4.6, 3.0, True),
        (51, -72, 13, 18, 5.4, 3.6, False),
        (65, -54, 11, 15, 4.8, 3.2, True),
        (49, -38, 12, 17, 5.2, 3.5, False),
        (65, -19, 13, 17, 5.0, 3.4, True),
        (49, -3, 10, 14, 4.4, 2.8, True),
        (64, 16, 12, 16, 5.0, 3.3, False),
        (48, 38, 11, 15, 4.6, 3.0, True),
    ]
    for i, (hx, hy, hw, hd, hh, rh, ruined) in enumerate(extra_houses):
        objs += gable_building("WardHouse_%02d" % i, hx, hy, hw, hd, hh, rh, m,
                               ruined=ruined)

    # outer low breastwork, split around the drawbridge approach
    objs += wall_segment("OuterBreastwork_L", (-108, -137), (-19, -137), m,
                         height=6.0, thickness=4.0, outward=(0, -1),
                         crenels=True, buttresses=False, oath=False)
    objs += wall_segment("OuterBreastwork_R", (19, -137), (108, -137), m,
                         height=6.0, thickness=4.0, outward=(0, -1),
                         crenels=True, buttresses=False, oath=False)
    for side in (-1, 1):
        tower("OuterWatchtower_%s" % side, side * 62, -137, m,
              radius=5.2, height=17.0, col=COL_WALLS,
              crystal_top=False, seed=1650 + side)
        # pointed anti-cavalry spikes on the outer bank
        for i in range(11):
            x = side * (24 + i * 7.0)
            y = -131.5 + RND.uniform(-0.8, 0.8)
            objs.append(limb("OuterSpike_%s_%02d" % (side, i),
                             (x, y, -0.4), (x + RND.uniform(-0.5, 0.5),
                                            y + RND.uniform(-0.4, 0.4), 2.4),
                             0.22, 0.03, m["wood"], vertices=6,
                             bevel=0.01, col=COL_PROPS))
    return objs


def build_sanctuary(m, root):
    objs = []
    # three circular tiers
    radii = [38, 35, 32]
    for i, r in enumerate(radii):
        objs.append(cylinder("Sanct_Tier_%d" % i, (0, 0, 0.3 + i * 0.6),
                             r, 0.6, m["paving"], vertices=96,
                             bevel=0.12, col=COL_SANCT))
        objs.append(cylinder("Sanct_TierTrim_%d" % i, (0, 0, 0.62 + i * 0.6),
                             r + 0.15, 0.16, m["ice_brick"], vertices=96,
                             bevel=0.05, col=COL_SANCT))
    # south staircase
    for i in range(6):
        z = 0.15 + i * 0.3
        y = -43 + i * 1.55
        objs.append(box("Sanct_Stair_%d" % i, (0, y, z / 2),
                        (15, 1.7, z), m["paving"], bevel=0.06,
                        col=COL_SANCT))

    # rune-inlaid circular floor
    objs.append(ring_plane("Sanct_RuneRing", 7.4, 30.5, 2.035, m["rune"],
                           col=COL_SANCT, segments=160, uv_radius=30.5))

    # colonnade, partly ruined
    ncols = 12
    col_radius = 29.0
    full = {0, 1, 2, 3, 6, 7, 8, 9}
    for i in range(ncols):
        a = math.tau * i / ncols + math.pi / ncols
        x, y = math.cos(a) * col_radius, math.sin(a) * col_radius
        objs.append(box("Sanct_ColumnBase_%02d" % i, (x, y, 2.25),
                        (3.2, 3.2, 0.9), m["ice_brick"], bevel=0.12,
                        rot=(0, 0, a), col=COL_SANCT))
        if i in full:
            h = RND.uniform(8.5, 10.5)
            objs.append(cylinder("Sanct_ColumnShaft_%02d" % i,
                                 (x, y, 2.7 + h / 2), 1.15, h,
                                 m["ice_brick"], vertices=10, bevel=0.08,
                                 col=COL_SANCT))
            objs.append(box("Sanct_ColumnCapital_%02d" % i,
                            (x, y, 2.7 + h + 0.5), (2.9, 2.9, 1.0),
                            m["ice_brick"], bevel=0.10, rot=(0, 0, a),
                            col=COL_SANCT))
            if i % 3 == 0:
                objs.append(crystal("Sanct_ColumnCrystal_%02d" % i,
                                    (x, y, 2.7 + h + 1.0), 0.65, 3.6,
                                    m["ice"], vertices=5,
                                    tilt=(0.12, 0.08, 0), col=COL_CRYSTAL,
                                    seed=400 + i))
        else:
            h = RND.uniform(2.2, 5.0)
            objs.append(cylinder("Sanct_BrokenColumn_%02d" % i,
                                 (x, y, 2.7 + h / 2), 1.15, h,
                                 m["ice_brick"], vertices=10, bevel=0.08,
                                 radius_top=1.0, col=COL_SANCT))
            for k in range(3):
                objs.append(crystal("Sanct_ColumnRubble_%02d_%d" % (i, k),
                                     (x + RND.uniform(-2.5, 2.5),
                                      y + RND.uniform(-2.5, 2.5), 1.9),
                                     RND.uniform(0.3, 0.7),
                                     RND.uniform(1.2, 2.8), m["ice"],
                                     vertices=5,
                                     tilt=(RND.uniform(-0.7, 0.7),
                                           RND.uniform(-0.7, 0.7), 0),
                                     col=COL_SANCT, seed=430 + i * 3 + k))

    # partial architrave ring: straight beams between full columns on north side
    for i in (6, 7, 8, 9, 0):
        a1 = math.tau * i / ncols + math.pi / ncols
        a2 = math.tau * (i + 1) / ncols + math.pi / ncols
        p1 = Vector((math.cos(a1) * col_radius, math.sin(a1) * col_radius, 0))
        p2 = Vector((math.cos(a2) * col_radius, math.sin(a2) * col_radius, 0))
        chord = (p2 - p1).length
        mid = (p1 + p2) * 0.5
        angle = math.atan2(p2.y - p1.y, p2.x - p1.x)
        z = 13.4
        objs.append(box("Sanct_Architrave_%02d" % i, (mid.x, mid.y, z),
                        (chord + 0.8, 2.0, 1.5), m["ice_brick"], bevel=0.12,
                        rot=(0, 0, angle), col=COL_SANCT))
        objs.append(box("Sanct_ArchitraveSnow_%02d" % i,
                        (mid.x, mid.y, z + 0.83),
                        (chord + 0.9, 2.1, 0.22), m["snow"], bevel=0.08,
                        rot=(0, 0, angle), col=COL_SNOW))

    # central altar and crystal
    objs.append(cylinder("Altar_Base", (0, 0, 2.35), 7.2, 1.1,
                         m["iron_dark"], vertices=8, bevel=0.16,
                         col=COL_SANCT))
    objs.append(cylinder("Altar_Top", (0, 0, 3.0), 6.2, 0.45,
                         m["ice_brick"], vertices=8, bevel=0.12,
                         col=COL_SANCT))
    objs.append(crystal("Altar_CentralCrystal", (0, 0, 3.2),
                        2.1, 10.5, m["ice"], vertices=7,
                        tilt=(0.05, -0.08, 0.1), col=COL_CRYSTAL, seed=501))
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        objs.append(crystal("Altar_Satellite_%d" % i,
                            (math.cos(a) * 4.6, math.sin(a) * 4.6, 3.15),
                            0.7, 4.2 + (i % 2) * 1.4, m["ice"], vertices=6,
                            tilt=(math.sin(a) * 0.28, math.cos(a) * 0.28, 0),
                            col=COL_CRYSTAL, seed=510 + i))

    # snow drifts at the outer base
    for i in range(14):
        a = RND.uniform(0, math.tau)
        r = RND.uniform(33.5, 39.5)
        sc = RND.uniform(2.0, 4.5)
        objs.append(ico("Sanct_SnowDrift_%02d" % i,
                         (math.cos(a) * r, math.sin(a) * r, 0.35),
                         (sc, sc * 0.8, RND.uniform(0.6, 1.2)),
                         m["snow"], subdivisions=2, col=COL_SNOW,
                         noise=0.18, seed=540 + i))

    attach(root, *objs)
    return objs


# ---------------------------------------------------------------------------
# frost iron king + fused north wall
# ---------------------------------------------------------------------------

def build_king_fusion(m, root):
    king = []
    wall = []
    ki_mat = m["king_iron"]
    kd_mat = m["king_dark"]

    def kb(*args, **kwargs):
        kwargs.setdefault("col", COL_KING)
        ob = box(*args, **kwargs)
        king.append(ob)
        return ob

    def kc(*args, **kwargs):
        kwargs.setdefault("col", COL_KING)
        ob = cylinder(*args, **kwargs)
        king.append(ob)
        return ob

    def kl(*args, **kwargs):
        kwargs.setdefault("col", COL_KING)
        ob = limb(*args, **kwargs)
        king.append(ob)
        return ob

    def kico(*args, **kwargs):
        kwargs.setdefault("col", COL_KING)
        ob = ico(*args, **kwargs)
        king.append(ob)
        return ob

    def kx(*args, **kwargs):
        kwargs.setdefault("col", COL_CRYSTAL)
        ob = crystal(*args, **kwargs)
        king.append(ob)
        return ob

    # ---- massive north wall / niche body (local y=0, south face y=-6) ----
    wall.append(box("KingWall_CentralMass", (0, 0, 18), (48, 12, 36),
                    m["ice_brick"], bevel=0.25, col=COL_WALLS))
    wall.append(box("KingWall_TopSnow", (0, 0, 36.25), (48.6, 12.6, 0.55),
                    m["snow"], bevel=0.2, col=COL_SNOW))

    # side piers that physically overlap the king's outer arms/shoulders
    for side in (-1, 1):
        wall.append(box("KingWall_GripPier_%s" % side,
                        (side * 13.2, -4.2, 15.5), (7.2, 9.5, 27),
                        m["ice_brick"], bevel=0.35, col=COL_WALLS))
        wall.append(box("KingWall_GripShoulder_%s" % side,
                        (side * 10.8, -6.6, 21.2), (7.8, 5.2, 4.2),
                        m["ice_brick"], bevel=0.3, rot=(0.08, 0, side * 0.12),
                        col=COL_WALLS))
        # broken masonry teeth at the top of the grip
        for k in range(3):
            wall.append(box("KingWall_GripTooth_%s_%d" % (side, k),
                            (side * (10.5 + k * 2.1), -5.2,
                             28.5 + RND.uniform(-0.8, 1.2)),
                            (1.8, 3.0, RND.uniform(2.0, 4.5)),
                            m["ice_brick"], bevel=0.1,
                            rot=(0, 0, RND.uniform(-0.15, 0.15)),
                            col=COL_WALLS))
        # lower encasement growing over the outer thighs
        wall.append(box("KingWall_LowerGrip_%s" % side,
                        (side * 10.2, -10.5, 6.0), (7.5, 8.0, 8.0),
                        m["ice_brick"], bevel=0.3, col=COL_WALLS))
        for k in range(3):
            wall.append(box("KingWall_LowerBlock_%s_%d" % (side, k),
                            (side * (7.8 + k * 2.2), -14.0 + k * 0.8,
                             3.0 + k * 1.7),
                            (3.2, 3.6, 2.2), m["ice_brick"], bevel=0.12,
                            rot=(0.05, 0, side * 0.08), col=COL_WALLS))

    # masonry ribs grow out of the wall and cross the shoulder/arm seams.
    # These are deliberately interpenetrating with the armor, not floating.
    for side in (-1, 1):
        for k in range(2):
            rib = oriented_box(
                "KingWall_FusionRib_%s_%d" % (side, k),
                (side * (13.0 - k * 0.8), -5.7, 23.2 - k * 2.4),
                (side * (8.4 + k * 0.7), -10.9 - k * 0.5, 21.4 - k * 2.0),
                2.5 - k * 0.3, 2.1, m["ice_brick"], bevel=0.22,
                col=COL_WALLS)
            wall.append(rib)
        wall.append(box("KingWall_ThighFusion_%s" % side,
                        (side * 8.6, -15.4, 8.4), (3.6, 4.6, 2.6),
                        m["ice_brick"], bevel=0.24,
                        rot=(0.08, 0, side * 0.12), col=COL_WALLS))
        wall.append(ico("King_ContactUpperArm_%s" % side,
                        (side * 9.2, -7.4, 18.8), (2.6, 0.8, 3.0),
                        m["contact"], subdivisions=2, col=COL_WALLS,
                        noise=0.22, seed=620 + side))

    # arch framing the seated figure
    spring_z = 18.0
    arch_r = 15.6
    for side in (-1, 1):
        wall.append(box("KingArch_Pier_%s" % side,
                        (side * arch_r, -7.4, spring_z / 2 + 1.5),
                        (3.4, 4.2, spring_z + 3.0),
                        m["ice_brick"], bevel=0.16, col=COL_WALLS))
    for i in range(19):
        theta = math.pi * (i + 0.5) / 19
        x = math.cos(theta) * arch_r
        z = spring_z + math.sin(theta) * arch_r
        wall.append(box("KingArch_Voussoir_%02d" % i, (x, -7.4, z),
                        (2.7, 4.2, 2.3), m["ice_brick"], bevel=0.10,
                        rot=(0, math.pi / 2 - theta, 0), col=COL_WALLS))

    # plinth / fused seat, no throne iconography
    wall.append(box("King_Platform", (0, -14.5, 1.0), (28, 31, 2.0),
                    m["paving"], bevel=0.25, col=COL_WALLS))
    for i in range(3):
        h = 0.7 - i * 0.15
        wall.append(box("King_PlatformStep_%d" % i,
                        (0, -31.5 - i * 1.4, h / 2),
                        (20 + i * 2, 1.6, h),
                        m["ice_brick"], bevel=0.08, col=COL_WALLS))

    # contact crevice darkness where body enters masonry
    for side in (-1, 1):
        wall.append(ico("King_ContactShoulder_%s" % side,
                        (side * 7.4, -6.25, 20.2), (3.0, 0.7, 3.4),
                        m["contact"], subdivisions=2, col=COL_WALLS,
                        noise=0.25, seed=600 + side))
        wall.append(ico("King_ContactHip_%s" % side,
                        (side * 5.0, -7.0, 10.4), (4.2, 1.0, 3.2),
                        m["contact"], subdivisions=2, col=COL_WALLS,
                        noise=0.25, seed=610 + side))

    # ---- seated king ----
    # pelvis and torso core
    kb("King_Pelvis", (0, -8.2, 10.4), (9.6, 6.6, 5.4),
       kd_mat, bevel=0.55)
    torso = loft("King_TorsoCore", [
        (11.2, -8.3, 4.5, 3.1),
        (14.2, -8.4, 5.2, 3.4),
        (17.6, -8.3, 6.3, 3.6),
        (20.2, -8.0, 7.5, 3.4),
        (21.4, -7.8, 6.8, 2.9),
    ], 12, kd_mat, col=COL_KING, smooth=True)
    king.append(torso)

    # chest cuirass + central ridge
    kb("King_ChestPlate", (0, -11.45, 17.7), (11.4, 1.5, 6.3),
       ki_mat, bevel=0.45, rot=(-0.06, 0, 0))
    kb("King_ChestRidge", (0, -12.3, 17.9), (0.8, 0.5, 5.4),
       kd_mat, bevel=0.18)
    kb("King_ChestUpperLip", (0, -11.7, 20.9), (13.2, 2.2, 1.1),
       ki_mat, bevel=0.22, rot=(-0.10, 0, 0))
    # gorget and two distinct pectoral plates (layered plate language)
    kb("King_Gorget", (0, -11.3, 21.6), (8.6, 2.4, 1.4),
       kd_mat, bevel=0.32, rot=(-0.12, 0, 0))
    for side in (-1, 1):
        kb("King_Pectoral_%s" % side, (side * 2.9, -12.28, 18.9),
           (5.3, 0.9, 3.5), ki_mat, bevel=0.38,
           rot=(-0.08, 0, side * -0.055))
        kb("King_PectoralRidge_%s" % side, (side * 2.9, -12.82, 19.0),
           (0.35, 0.22, 2.5), kd_mat, bevel=0.08,
           rot=(-0.08, 0, side * -0.055))
    # abdominal lames
    for i in range(4):
        z = 12.2 + i * 1.35
        w = 8.7 + i * 0.55
        kb("King_AbdomenLame_%d" % i, (0, -11.35, z),
           (w, 1.35, 1.05), ki_mat if i % 2 else kd_mat,
           bevel=0.18, rot=(-0.10, 0, 0))
    # oath inscription band across chest
    kb("King_ChestOathBand", (0, -12.86, 17.4), (7.4, 0.08, 0.7),
       m["oath"], bevel=0.02)
    # fauld + overlapping tassets over the seated thighs
    kb("King_Fauld", (0, -11.6, 11.9), (9.8, 2.0, 1.4),
       kd_mat, bevel=0.24, rot=(-0.08, 0, 0))
    for side in (-1, 1):
        for i in range(3):
            kb("King_Tasset_%s_%d" % (side, i),
               (side * (2.5 + i * 1.85), -12.7 - i * 1.35, 10.1 - i * 0.25),
               (1.55, 1.05, 3.9 - i * 0.35), ki_mat if i != 1 else kd_mat,
               bevel=0.16, rot=(-0.28, 0, side * 0.05))

    # shoulders, arms, hands
    for side in (-1, 1):
        s = side
        # pauldron stacked slabs
        kb("King_PauldronBase_%s" % s, (s * 8.4, -8.2, 20.6),
           (6.4, 7.4, 3.0), ki_mat, bevel=0.65,
           rot=(0.06, 0, s * -0.16))
        kb("King_PauldronTop_%s" % s, (s * 8.7, -8.0, 22.2),
           (6.9, 7.0, 1.2), kd_mat, bevel=0.35,
           rot=(0.04, 0, s * -0.12))
        kb("King_PauldronOuterLame_%s" % s, (s * 10.7, -8.7, 19.4),
           (1.4, 6.3, 3.6), ki_mat, bevel=0.28,
           rot=(0.02, 0, s * -0.10))
        # second/third shoulder lames overlapping the upper arm
        for li in range(2):
            kb("King_PauldronLame_%s_%d" % (s, li),
               (s * (9.1 + li * 0.5), -9.0 - li * 0.7, 19.6 - li * 1.25),
               (5.4 - li * 0.5, 5.8, 0.9), kd_mat if li == 0 else ki_mat,
               bevel=0.20, rot=(0.08, 0, s * -0.10))
        # upper arm
        kl("King_UpperArm_%s" % s,
           (s * 8.8, -8.5, 19.4), (s * 9.5, -12.2, 15.2),
           2.5, 2.15, kd_mat, vertices=10)
        oriented = oriented_box("King_UpperArmor_%s" % s,
                                (s * 9.3, -9.6, 18.7),
                                (s * 9.9, -12.3, 15.5),
                                4.5, 1.3, ki_mat, bevel=0.22,
                                col=COL_KING)
        king.append(oriented)
        # forearm
        kl("King_Forearm_%s" % s,
           (s * 9.5, -12.2, 15.2), (s * 7.4, -19.6, 11.8),
           2.2, 1.75, ki_mat, vertices=10)
        bracer = oriented_box("King_Bracer_%s" % s,
                              (s * 9.3, -13.3, 14.7),
                              (s * 7.7, -19.0, 12.0),
                              4.0, 1.2, kd_mat, bevel=0.18,
                              col=COL_KING)
        king.append(bracer)
        # hand resting on knee
        kb("King_Hand_%s" % s, (s * 6.3, -21.3, 11.0),
           (3.8, 4.4, 2.0), kd_mat, bevel=0.45,
           rot=(0.15, 0, s * 0.08))
        for f in range(4):
            kb("King_Finger_%s_%d" % (s, f),
               (s * (5.1 + f * 0.75), -23.0, 10.55),
               (0.55, 1.7, 0.65), ki_mat, bevel=0.18,
               rot=(0.25, 0, 0))

        # thigh and knee
        kl("King_Thigh_%s" % s,
           (s * 4.4, -9.6, 10.4), (s * 6.1, -20.4, 9.7),
           3.25, 2.75, kd_mat, vertices=12)
        thigh_plate = oriented_box("King_ThighPlate_%s" % s,
                                   (s * 4.7, -11.6, 12.0),
                                   (s * 6.0, -18.9, 11.3),
                                   5.2, 1.25, ki_mat, bevel=0.25,
                                   col=COL_KING)
        king.append(thigh_plate)
        kico("King_KneeCop_%s" % s, (s * 6.2, -21.1, 9.5),
           (3.2, 2.7, 2.2), ki_mat, subdivisions=2, noise=0.05,
           seed=650 + s)
        kx("King_KneeSpike_%s" % s, (s * 6.2, -23.2, 9.6),
           0.55, 2.8, m["ice"], vertices=5,
           tilt=(math.pi / 2, 0, 0), seed=660 + s)
        # shin and boot
        kl("King_Shin_%s" % s,
           (s * 6.2, -21.0, 8.2), (s * 6.8, -22.0, 3.3),
           2.5, 1.85, kd_mat, vertices=10)
        greave = oriented_box("King_Greave_%s" % s,
                              (s * 6.25, -22.6, 7.8),
                              (s * 6.7, -23.1, 3.9),
                              4.2, 1.0, ki_mat, bevel=0.2,
                              col=COL_KING)
        king.append(greave)
        kb("King_Boot_%s" % s, (s * 6.9, -24.2, 2.55),
           (4.4, 6.8, 2.7), kd_mat, bevel=0.45)

        # ice growing from armor seams
        kx("King_ShoulderIce_%s_A" % s, (s * 9.8, -8.2, 22.8),
           0.75, 4.4, m["ice"], vertices=5,
           tilt=(0.15, s * 0.32, 0), seed=680 + s)
        kx("King_ShoulderIce_%s_B" % s, (s * 7.4, -7.4, 22.6),
           0.55, 3.1, m["ice"], vertices=5,
           tilt=(-0.1, s * -0.22, 0), seed=690 + s)
        # snow accumulation on horizontal armor
        kico("King_ShoulderSnow_%s" % s, (s * 8.6, -8.3, 22.85),
           (3.0, 3.2, 0.55), m["snow"], subdivisions=2, noise=0.16,
           seed=700 + s)
        kico("King_KneeSnow_%s" % s, (s * 6.2, -21.0, 11.2),
           (2.3, 1.8, 0.4), m["snow"], subdivisions=2, noise=0.15,
           seed=710 + s)

    # neck, featureless face block, cranial ice crown
    kc("King_Neck", (0, -8.2, 22.2), 2.2, 2.2, kd_mat,
       vertices=10, bevel=0.12)
    helm = loft("King_Helm", [
        (22.8, -8.2, 2.8, 2.6),
        (24.4, -8.3, 3.1, 2.8),
        (26.4, -8.2, 2.9, 2.6),
        (27.8, -8.0, 2.1, 2.0),
    ], 8, ki_mat, col=COL_KING, smooth=False)
    king.append(helm)
    # one solid slab of dark ice where a face would be; no eyes, no openings
    # featureless tapered face plate: one solid piece of dark ice
    fz0, fz1 = 23.0, 27.2
    wt, wb = 4.7, 3.4
    yf, yb = -11.16, -10.55
    verts = [
        (-wb / 2, yf, fz0), (wb / 2, yf, fz0),
        (wt / 2, yf, fz1), (-wt / 2, yf, fz1),
        (-wb / 2, yb, fz0), (wb / 2, yb, fz0),
        (wt / 2, yb, fz1), (-wt / 2, yb, fz1),
    ]
    faces = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7),
             (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]
    face_plate = mesh_obj("King_FaceIceSlab", verts, faces, m["ice_dark"],
                          col=COL_KING, smooth=False)
    add_bevel(face_plate, 0.22, 2)
    king.append(face_plate)
    kb("King_HelmBrow", (0, -11.1, 27.1), (5.4, 0.9, 0.9),
       kd_mat, bevel=0.18)
    kb("King_HelmCheekL", (-2.5, -10.7, 24.4), (0.9, 1.2, 3.2),
       ki_mat, bevel=0.2)
    kb("King_HelmCheekR", (2.5, -10.7, 24.4), (0.9, 1.2, 3.2),
       ki_mat, bevel=0.2)

    crown_specs = [
        (0.0, -7.7, 27.4, 1.15, 8.2, 0.02, 0.0),
        (-2.0, -7.9, 27.2, 0.85, 6.2, -0.05, -0.28),
        (2.0, -7.9, 27.2, 0.85, 6.6, -0.05, 0.28),
        (-3.7, -8.1, 26.7, 0.7, 4.8, 0.08, -0.48),
        (3.7, -8.1, 26.7, 0.7, 5.1, 0.08, 0.48),
        (-1.1, -6.3, 27.0, 0.6, 5.2, -0.32, -0.10),
        (1.2, -6.4, 27.0, 0.6, 5.6, -0.30, 0.12),
    ]
    for i, (x, y, z, r, h, rx, ry) in enumerate(crown_specs):
        kx("King_CrownShard_%d" % i, (x, y, z), r, h, m["ice"],
           vertices=6, tilt=(rx, ry, 0), seed=730 + i)

    # rivets on chest, faulds, bracers
    for side in (-1, 1):
        for row in range(3):
            for col in range(4):
                x = side * (2.0 + col * 1.25)
                z = 16.0 + row * 1.7
                kico("King_Rivet_%s_%d_%d" % (side, row, col),
                   (x, -12.25, z), (0.17, 0.10, 0.17), kd_mat,
                   subdivisions=1, seed=800 + row * 4 + col)

    # snow at the base and around boots
    for i in range(10):
        x = RND.uniform(-12, 12)
        y = RND.uniform(-29, -16)
        sc = RND.uniform(1.5, 3.4)
        wall.append(ico("King_BaseSnow_%02d" % i, (x, y, 0.5),
                        (sc, sc * 0.8, RND.uniform(0.5, 1.0)),
                        m["snow"], subdivisions=2, col=COL_SNOW,
                        noise=0.18, seed=820 + i))

    attach(root, *(king + wall))
    return king, wall


def build_worshippers(m):
    objs = []
    for row in range(2):
        for i in range(4):
            x = -7.5 + i * 5.0 + (row % 2) * 1.2
            y = 56.5 + row * 3.0
            # kneeling cloaked figure, roughly 1.4 m tall
            body = cylinder("Worshipper_Body_%d_%d" % (row, i),
                            (x, y, 0.85), 0.55, 1.3, m["iron_dark"],
                            vertices=7, radius_top=0.38, bevel=0.05,
                            col=COL_PROPS)
            objs.append(body)
            head = ico("Worshipper_Head_%d_%d" % (row, i),
                       (x, y - 0.05, 1.65), (0.28, 0.28, 0.32),
                       m["ice_brick"], subdivisions=1, col=COL_PROPS)
            objs.append(head)
            # simple shield/back plate
            objs.append(box("Worshipper_Shield_%d_%d" % (row, i),
                            (x, y + 0.38, 0.9), (0.8, 0.12, 1.1),
                            m["iron_dark"], bevel=0.08, col=COL_PROPS))
    return objs


# ---------------------------------------------------------------------------
# crystal spires
# ---------------------------------------------------------------------------

def build_crystal_cluster(m, root, variant=0):
    objs = []
    specs = [
        (0, 0, 0, 2.8, 30, 0.04, 0.02),
        (-4.5, 1.5, 0, 1.8, 21, 0.10, -0.18),
        (4.2, -1.0, 0, 1.5, 17, -0.06, 0.22),
        (-2.0, -4.0, 0, 1.2, 13, 0.18, 0.05),
        (3.5, 4.0, 0, 1.0, 11, -0.15, 0.12),
        (-6.5, -2.5, 0, 0.9, 9, 0.22, -0.3),
    ]
    if variant == 1:
        specs = [(x * 0.8, y * 0.8, z, r * 0.8, h * 0.7, rx, ry)
                 for x, y, z, r, h, rx, ry in specs]
    for i, (x, y, z, r, h, rx, ry) in enumerate(specs):
        objs.append(crystal("CrystalSpire_%d_%d" % (variant, i),
                            (x, y, z), r, h, m["ice"], vertices=6,
                            tilt=(rx, ry, i * 0.4), col=COL_CRYSTAL,
                            seed=900 + variant * 20 + i))
        # icy plinth
        objs.append(ico("CrystalBase_%d_%d" % (variant, i),
                         (x, y, 0.4), (r * 1.8, r * 1.6, 0.8),
                         m["snow"], subdivisions=1, col=COL_SNOW,
                         noise=0.2, seed=910 + i))
    attach(root, *objs)
    return objs


# ---------------------------------------------------------------------------
# frozen harbour / ships
# ---------------------------------------------------------------------------

def build_shipwreck(m, root, variant=0):
    objs = []
    length = 30.0
    stations = [-15, -12, -7, 0, 7, 12, 15]
    widths = [0.2, 3.4, 4.7, 5.0, 4.4, 2.8, 0.15]
    # cross sections: left gunwale, left bilge, keel, right bilge, right gunwale
    verts = []
    for y, w in zip(stations, widths):
        top = 2.2
        verts += [
            (-w, y, top),
            (-w * 0.88, y, -0.6),
            (-w * 0.42, y, -2.5),
            (0.0, y, -3.1),
            (w * 0.42, y, -2.5),
            (w * 0.88, y, -0.6),
            (w, y, top),
        ]
    faces = []
    ring = 7
    for s in range(len(stations) - 1):
        for i in range(ring - 1):
            a = s * ring + i
            b = a + 1
            c = (s + 1) * ring + i + 1
            d = (s + 1) * ring + i
            faces.append((a, b, c, d))
        # deck closes the top between gunwales
        a = s * ring
        b = (s + 1) * ring
        c = (s + 1) * ring + ring - 1
        d = s * ring + ring - 1
        faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(ring))))
    base = (len(stations) - 1) * ring
    faces.append(tuple(base + i for i in range(ring)))
    hull = mesh_obj("Ship_Hull", verts, faces, m["wood"], col=COL_HARBOR,
                    smooth=True)
    objs.append(hull)

    # deck planks as cross beams
    for i in range(13):
        y = -12 + i * 1.9
        w = 4.2 * (1 - abs(y) / 18)
        if w < 0.8:
            continue
        if variant == 0 and i in (5, 6, 7):
            continue  # broken deck gap
        objs.append(box("Ship_DeckPlank_%02d" % i, (0, y, 2.28),
                        (w * 1.9, 1.7, 0.16), m["wood"], bevel=0.03,
                        col=COL_HARBOR))
    # ribs / gunwale beams
    for i, y in enumerate(stations[1:-1]):
        w = widths[i + 1]
        objs.append(box("Ship_Rib_%02d" % i, (0, y, 1.2),
                        (w * 2.05, 0.35, 0.35), m["iron_dark"],
                        bevel=0.04, col=COL_HARBOR))

    # raised sterncastle / forecastle give the wreck a readable silhouette
    if variant == 0:
        objs.append(box("Ship_Sterncastle", (0, 9.6, 3.5),
                        (7.2, 5.2, 2.6), m["wood"], bevel=0.12,
                        col=COL_HARBOR))
        objs.append(box("Ship_SterncastleSnow", (0, 9.6, 4.95),
                        (7.5, 5.5, 0.28), m["snow"], bevel=0.10,
                        col=COL_SNOW))
        objs.append(box("Ship_Forecastle", (0, -10.2, 3.0),
                        (5.4, 3.8, 1.7), m["wood"], bevel=0.10,
                        rot=(0.06, 0, 0), col=COL_HARBOR))
        for side in (-1, 1):
            for i in range(6):
                y = -8 + i * 3.4
                w = 4.3 * (1 - abs(y) / 20)
                objs.append(cylinder("Ship_RailPost_%s_%d" % (side, i),
                                     (side * w, y, 3.0), 0.07, 1.2,
                                     m["wood"], vertices=5, bevel=0.01,
                                     col=COL_HARBOR))

    # mast(s), yards, rigging
    mast_h = 18 if variant == 0 else 11
    mast = cylinder("Ship_Mast", (0, 2.0, 2.3 + mast_h / 2), 0.32,
                    mast_h, m["wood"], vertices=8, bevel=0.03,
                    rot=(0.10 if variant == 0 else -0.28, 0.04, 0),
                    col=COL_HARBOR)
    objs.append(mast)
    if variant == 0:
        yard = cylinder("Ship_Yard", (0.4, 2.0, 13.2), 0.18, 10.5,
                        m["wood"], vertices=7, bevel=0.02,
                        rot=(0, math.pi / 2, 0.12), col=COL_HARBOR)
        objs.append(yard)
        # frozen, torn sail
        sail = banner_mesh("Ship_TornSail", 0.4, 1.9, 12.8, 8.8, 7.0,
                           m, COL_HARBOR, facing=1.0, seed=1000 + variant)
        sail.rotation_euler.x = 0.04
        objs.append(sail)
        # rigging
        top = (0.8, 2.0, 20.0)
        for end in ((0, -14, 2.4), (0, 14, 2.4), (-4.5, 2, 2.3), (4.5, 2, 2.3)):
            pts = [top, ((top[0] + end[0]) / 2, (top[1] + end[1]) / 2, 10.0),
                   end]
            objs.append(tube_curve("Ship_Rigging_%d" % len(objs), pts,
                                   0.045, m["rope"], col=COL_HARBOR))
    else:
        # broken mast stub and scattered spar
        objs.append(cylinder("Ship_BrokenSpar", (2.0, -5, 3.2), 0.22, 9.0,
                             m["wood"], vertices=7, bevel=0.02,
                             rot=(math.pi / 2.3, 0.2, 0.4), col=COL_HARBOR))

    # ice coating and icicles
    for i in range(10):
        y = RND.uniform(-12, 12)
        w = 3.5 * (1 - abs(y) / 18)
        x = RND.uniform(-w, w)
        sc = RND.uniform(0.8, 2.0)
        objs.append(ico("Ship_Ice_%02d" % i, (x, y, 2.5),
                        (sc, sc * 1.3, RND.uniform(0.3, 0.8)),
                        m["snow"], subdivisions=1, col=COL_SNOW,
                        noise=0.2, seed=1040 + i))
    for side in (-1, 1):
        for i in range(7):
            y = -11 + i * 3.4
            w = 4.2 * (1 - abs(y) / 18)
            objs.append(crystal("Ship_Icicle_%s_%d" % (side, i),
                                (side * w, y, 1.8), 0.16,
                                RND.uniform(0.8, 2.2), m["ice"], vertices=5,
                                tilt=(math.pi, 0, 0), col=COL_HARBOR,
                                seed=1060 + i))
    # ice pressure ridges around the hull
    for i in range(8):
        a = i * math.tau / 8 + RND.uniform(-0.2, 0.2)
        objs.append(crystal("Ship_IcePressure_%d" % i,
                            (math.cos(a) * 8.0, math.sin(a) * 15.0, -1.5),
                            RND.uniform(0.5, 1.2), RND.uniform(1.5, 4.0),
                            m["ice"], vertices=5,
                            tilt=(RND.uniform(-0.5, 0.5),
                                  RND.uniform(-0.5, 0.5), 0),
                            col=COL_HARBOR, seed=1080 + i))

    attach(root, *objs)
    return objs


def build_harbor(m):
    objs = []
    # quay wall along the east side of the city
    objs.append(box("Harbor_QuayWall", (88, 5, -0.65), (4, 104, 3.4),
                    m["ice_brick"], bevel=0.18, col=COL_HARBOR))
    objs.append(box("Harbor_QuaySnow", (88, 5, 1.1), (4.4, 104, 0.35),
                    m["snow"], bevel=0.12, col=COL_SNOW))
    # wooden dock projecting east
    for i in range(26):
        y = -36 + i * 2.0
        objs.append(box("Harbor_DockPlank_%02d" % i, (98, y, 0.35),
                        (15, 1.85, 0.25), m["wood"], bevel=0.03,
                        col=COL_HARBOR))
        if i % 4 == 0:
            for x in (91.5, 104.5):
                objs.append(cylinder("Harbor_DockPiling_%02d_%s" % (i, x),
                                     (x, y, -0.7), 0.28, 3.4, m["wood"],
                                     vertices=7, bevel=0.03, col=COL_HARBOR))
    # dockside crane
    objs.append(cylinder("Harbor_CraneBase", (92, 30, 1.6), 1.8, 2.6,
                         m["iron_dark"], vertices=8, bevel=0.1,
                         col=COL_HARBOR))
    objs.append(cylinder("Harbor_CraneMast", (92, 30, 8), 0.45, 13,
                         m["wood"], vertices=8, bevel=0.04, col=COL_HARBOR))
    objs.append(oriented_box("Harbor_CraneArm", (92, 30, 14),
                             (106, 30, 11), 0.55, 0.55, m["wood"],
                             bevel=0.04, col=COL_HARBOR))
    objs.append(tube_curve("Harbor_CraneRope",
                           [(105, 30, 11), (105, 30, 3.0)], 0.05,
                           m["rope"], col=COL_HARBOR))

    # wind-packed snow patches on the ice
    for i in range(18):
        x = RND.uniform(94, 196)
        y = RND.uniform(-82, 88)
        sc = RND.uniform(2.5, 8.0)
        objs.append(ico("Harbor_SnowPatch_%02d" % i, (x, y, -1.48),
                        (sc, sc * RND.uniform(0.5, 1.3), 0.18),
                        m["snow"], subdivisions=1, col=COL_SNOW,
                        noise=0.22, seed=1700 + i))

    # ships
    ship_specs = [
        ((128, -24, -1.15), 0.32, 1.05, 0),
        ((143, 36, -1.25), -0.55, 0.88, 1),
        ((108, 60, -1.35), 0.12, 0.58, 1),
    ]
    for i, (loc, rz, scale, variant) in enumerate(ship_specs):
        root = empty_root("ShipWreck_%d_Root" % i, COL_HARBOR)
        ship_objs = build_shipwreck(m, root, variant=variant)
        root.location = loc
        root.rotation_euler = (0.03 * (i + 1), 0.02, rz)
        root.scale = (scale, scale, scale)
        objs += ship_objs

    # harbour warehouse / fisher huts on the quay
    for i, y in enumerate((-28, -8, 44)):
        x = 84.5
        objs.append(box("Harbor_Hut_%d" % i, (x, y, 2.4), (7, 9, 4.2),
                        m["wood"], bevel=0.12, col=COL_HARBOR))
        roof = box("Harbor_HutRoof_%d" % i, (x, y, 4.9), (8.2, 10.2, 0.8),
                   m["ice_brick"], bevel=0.18, rot=(0, 0.08, 0),
                   col=COL_HARBOR)
        objs.append(roof)
        objs.append(box("Harbor_HutSnow_%d" % i, (x, y, 5.4), (8.4, 10.4, 0.3),
                        m["snow"], bevel=0.12, col=COL_SNOW))
    return objs


# ---------------------------------------------------------------------------
# cracks / rubble / distant landscape
# ---------------------------------------------------------------------------

def random_crack(m, start, angle, length, col, z, width=0.07, seed=0,
                 branch=True, glow=False):
    rng = random.Random(seed)
    points = [Vector((start[0], start[1], z))]
    x, y = start
    a = angle
    steps = max(4, int(length / 2.0))
    for i in range(steps):
        a += rng.uniform(-0.38, 0.38)
        step = length / steps * rng.uniform(0.7, 1.25)
        x += math.cos(a) * step
        y += math.sin(a) * step
        points.append(Vector((x, y, z)))
    objs = [tube_curve("IceCrack", points, width,
                       m["crack_glow"] if glow else m["crack"], col=col)]
    if branch and length > 10:
        for k in range(2):
            idx = rng.randint(2, len(points) - 3)
            p = points[idx]
            objs += random_crack(
                m, (p.x, p.y), a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1),
                length * rng.uniform(0.25, 0.45), col, z,
                width * 0.6, seed + 50 + k, branch=False, glow=glow)
    return objs


def build_cracks_and_rubble(m):
    objs = []
    # harbour ice cracks
    for i in range(13):
        x = RND.uniform(92, 190)
        y = RND.uniform(-80, 85)
        objs += random_crack(m, (x, y), RND.uniform(0, math.tau),
                             RND.uniform(12, 42), COL_SNOW, -1.51,
                             width=RND.uniform(0.05, 0.14), seed=1200 + i,
                             branch=True, glow=(i % 5 == 0))
    # moat cracks
    for i in range(5):
        objs += random_crack(m, (RND.uniform(-90, 90), RND.uniform(-126, -114)),
                             RND.uniform(0, math.tau), RND.uniform(8, 22),
                             COL_SNOW, -1.68, width=0.06,
                             seed=1250 + i, branch=True)
    # street / plaza cracks, mostly near edges
    for i in range(9):
        side = RND.choice([-1, 1])
        x = side * RND.uniform(5, 10)
        y = RND.uniform(-88, -8)
        objs += random_crack(m, (x, y), RND.uniform(0, math.tau),
                             RND.uniform(4, 12), COL_SNOW, 0.13,
                             width=0.035, seed=1280 + i, branch=False)
    # fallen masonry near walls and gate
    for i in range(34):
        if i < 18:
            x = RND.choice([-1, 1]) * RND.uniform(28, 78)
            y = GATE_Y + RND.uniform(-10, 12)
        else:
            x = RND.choice([-1, 1]) * RND.uniform(86, 96)
            y = RND.uniform(-70, 80)
        sc = RND.uniform(0.5, 2.0)
        ob = box("Rubble_%02d" % i, (x, y, sc * 0.45),
                 (sc * RND.uniform(1.0, 2.2), sc * RND.uniform(0.8, 1.6),
                  sc * RND.uniform(0.6, 1.2)),
                 m["ice_brick"], bevel=0.12,
                 rot=(RND.uniform(-0.4, 0.4), RND.uniform(-0.4, 0.4),
                      RND.uniform(0, math.tau)), col=COL_PROPS)
        objs.append(ob)
        if i % 3 == 0:
            objs.append(ico("RubbleSnow_%02d" % i, (x, y, sc * 0.9),
                             (sc * 1.1, sc, sc * 0.35), m["snow"],
                             subdivisions=1, col=COL_SNOW, noise=0.2,
                             seed=1320 + i))
    return objs


def jagged_mountain(name, x, y, base_z, radius, height, m, seed):
    rng = random.Random(seed)
    seg = 9
    fractions = [0.0, 0.16, 0.42, 0.68, 0.86]
    radii = [1.05, 0.92, 0.62, 0.34, 0.15]
    verts = []
    for ri, (f, rf) in enumerate(zip(fractions, radii)):
        for i in range(seg):
            a = math.tau * i / seg + (ri % 2) * 0.13 + rng.uniform(-0.08, 0.08)
            r = radius * rf * rng.uniform(0.82, 1.18)
            verts.append((x + math.cos(a) * r + f * radius * 0.10,
                          y + math.sin(a) * r,
                          base_z + height * f + rng.uniform(-2.0, 2.0)))
    apex = len(verts)
    verts.append((x + radius * 0.16, y - radius * 0.05, base_z + height))
    faces = []
    for r in range(len(fractions) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            a = r * seg + i
            b = r * seg + j
            c = (r + 1) * seg + j
            d = (r + 1) * seg + i
            faces.append((a, b, c, d))
    for i in range(seg):
        j = (i + 1) % seg
        faces.append(((len(fractions) - 1) * seg + i,
                      (len(fractions) - 1) * seg + j, apex))
    faces.append(tuple(reversed(range(seg))))
    ob = mesh_obj(name, verts, faces, m["mountain"], col=COL_DISTANT,
                  smooth=False)
    ob.data.materials.append(m["snow"])
    for poly in ob.data.polygons:
        zc = sum(ob.data.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
        if zc > base_z + height * 0.58:
            poly.material_index = 1
    return ob


def build_distant_landscape(m):
    objs = []
    for i in range(18):
        a = math.tau * i / 18 + RND.uniform(-0.10, 0.10)
        r = RND.uniform(265, 365)
        x, y = math.cos(a) * r * 1.15, math.sin(a) * r * 1.25
        base_z = terrain_height(x, y) - 3.0
        radius = RND.uniform(30, 62)
        h = RND.uniform(55, 125)
        objs.append(jagged_mountain("DistantPeak_%02d" % i, x, y, base_z,
                                    radius, h, m, 1400 + i))
        if i % 2 == 0:
            objs.append(jagged_mountain(
                "DistantPeakSecondary_%02d" % i,
                x + RND.uniform(-45, 45), y + RND.uniform(-45, 45),
                base_z - 2, radius * 0.6, h * 0.62, m, 1450 + i))
    return objs


# ---------------------------------------------------------------------------
# king unique UV atlas + diffuse bake
# ---------------------------------------------------------------------------

def bake_king_all(king_objs, root):
    """Join the king, create a unique non-overlapping UV0 and bake one atlas.

    Each original material slot is replaced by an atlas variant that keeps
    suitable metallic/roughness/emission values.  All non-king geometry is
    hidden from the Cycles bake to keep the baking scene small.
    """
    scene = bpy.context.scene
    # hide the rest of the city from the bake
    hidden = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob not in king_objs and not ob.hide_render:
            ob.hide_render = True
            hidden.append(ob)

    ob = join_mesh_objects(king_objs, "King_Character")
    atlas = ob.data.uv_layers.new(name="Atlas")
    atlas.active = True
    atlas.active_render = True

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    try:
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66.0),
            island_margin=0.0022,
            area_weight=0.0,
            correct_aspect=True,
            scale_to_bounds=True,
        )
    except Exception as exc:
        print("smart project failed", exc)
    bpy.ops.object.mode_set(mode="OBJECT")

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    try:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = 4
    except Exception:
        pass
    scene.render.bake.use_clear = True
    scene.render.bake.margin = 12
    try:
        scene.render.bake.margin_type = "EXTEND"
    except Exception:
        pass

    res = 2048
    img_name = "king_atlas_basecolor"
    img = bpy.data.images.new(img_name, width=res, height=res, alpha=False)
    img.colorspace_settings.name = "sRGB"

    # Work on copies of the king's material slots. The environment may share
    # the originals; an emission override must never leak into its PBR shaders.
    old_mats = list(ob.data.materials)
    private_mats = []
    try:
        for idx, mat in enumerate(old_mats):
            if mat is None:
                continue
            private = mat.copy()
            private_mats.append(private)
            ob.data.materials[idx] = private
        # bake target image must be the active image node in every material slot
        for mat in ob.data.materials:
            nt = mat.node_tree if mat else None
            if nt is None:
                continue
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = img
            tex_node.location = (-300, 500)
            tex_node.select = True
            nt.nodes.active = tex_node

        # Bake the *base color* through an emission override: a diffuse-color
        # bake would incorrectly go dark on metallic armor.
        for mat in ob.data.materials:
            nt = mat.node_tree if mat else None
            if nt is None:
                continue
            bsdf = nt.nodes.get("Principled BSDF")
            out_node = nt.nodes.get("Material Output")
            if bsdf is None or out_node is None:
                continue
            em = nt.nodes.new("ShaderNodeEmission")
            em.location = (200, 300)
            if "Base Color" in bsdf.inputs and bsdf.inputs["Base Color"].links:
                src = bsdf.inputs["Base Color"].links[0].from_socket
                nt.links.new(src, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
            em.inputs["Strength"].default_value = 1.0
            for link in list(out_node.inputs["Surface"].links):
                nt.links.remove(link)
            nt.links.new(em.outputs["Emission"], out_node.inputs["Surface"])

        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        print("[BakeKing] baking 2048 base-color atlas, slots=", len(ob.data.materials))
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=12)

    finally:
        # Restore even if Cycles fails or is interrupted; originals retain their
        # node links, selection, active texture and material identity.
        for idx, original in enumerate(old_mats):
            ob.data.materials[idx] = original
        for private in private_mats:
            bpy.data.materials.remove(private)
        for other in hidden:
            if other.name in bpy.data.objects:
                other.hide_render = False

    out_dir = TEX
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / (img_name + ".png")
    img.file_format = "PNG"
    img.filepath_raw = str(png_path)
    img.save()
    print("[BakeKing] saved", png_path)

    # one atlas base-color image, PBR variant per original slot
    face_mats = [poly.material_index for poly in ob.data.polygons]
    new_mats = []
    for idx, old in enumerate(old_mats):
        name = old.name if old else f"slot_{idx}"
        mat = bpy.data.materials.new("M_KingAtlas_" + name.replace("M_", ""))
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-500, 200)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if "Crystal" in name:
            bsdf.inputs["Metallic"].default_value = 0.08
            bsdf.inputs["Roughness"].default_value = 0.16
            bsdf.inputs["Emission Color"].default_value = (0.06, 0.24, 0.31, 1)
            bsdf.inputs["Emission Strength"].default_value = 0.5
        elif "FaceIce" in name:
            bsdf.inputs["Metallic"].default_value = 0.18
            bsdf.inputs["Roughness"].default_value = 0.34
        elif "Snow" in name:
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.92
        elif "Oath" in name:
            bsdf.inputs["Metallic"].default_value = 0.35
            bsdf.inputs["Roughness"].default_value = 0.6
        elif "ArmorDark" in name:
            bsdf.inputs["Metallic"].default_value = 0.68
            bsdf.inputs["Roughness"].default_value = 0.5
        else:
            bsdf.inputs["Metallic"].default_value = 0.72
            bsdf.inputs["Roughness"].default_value = 0.42
        new_mats.append(mat)

    ob.data.materials.clear()
    for mat in new_mats:
        ob.data.materials.append(mat)
    for poly, mi in zip(ob.data.polygons, face_mats):
        poly.material_index = min(mi, len(new_mats) - 1)

    old_uv = ob.data.uv_layers.get("UVMap")
    if old_uv is not None and old_uv.name != "Atlas":
        ob.data.uv_layers.remove(old_uv)
    # re-fetch after layer removal: Blender invalidates the old reference
    atlas = ob.data.uv_layers.get("Atlas")
    if atlas is not None:
        atlas.name = "UVMap"
        atlas.active = True
        atlas.active_render = True
    ob["uv_mode"] = "custom"
    ob["king_atlas"] = True
    ob.parent = root

    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        pass
    return [ob]


# ---------------------------------------------------------------------------
# main build
# ---------------------------------------------------------------------------

def build(version: str):
    clear_scene()
    m = build_materials()

    build_terrain(m)

    # curtain walls: south / east / west / north
    wall_groups = []
    wall_groups += wall_segment("SouthWall_L", (-82, GATE_Y), (-26, GATE_Y), m)
    wall_groups += wall_segment("SouthWall_R", (26, GATE_Y), (82, GATE_Y), m)
    wall_groups += wall_segment("WestWall_S", (-82, GATE_Y), (-82, -20), m,
                                outward=(-1, 0))
    wall_groups += wall_segment("WestWall_N", (-82, -20), (-82, NORTH_Y), m,
                                outward=(-1, 0))
    wall_groups += wall_segment("EastWall_S", (82, GATE_Y), (82, -20), m,
                                outward=(1, 0))
    wall_groups += wall_segment("EastWall_N", (82, -20), (82, NORTH_Y), m,
                                outward=(1, 0))
    wall_groups += wall_segment("NorthWall_L", (-82, NORTH_Y), (-24, NORTH_Y), m,
                                outward=(0, 1))
    wall_groups += wall_segment("NorthWall_R", (24, NORTH_Y), (82, NORTH_Y), m,
                                outward=(0, 1))

    # corner / interval towers
    tower_specs = [
        ("Tower_SW", -82, GATE_Y, 8.0, 27),
        ("Tower_SE", 82, GATE_Y, 8.0, 27),
        ("Tower_NW", -82, NORTH_Y, 8.5, 29),
        ("Tower_NE", 82, NORTH_Y, 8.5, 29),
        ("Tower_W_Mid", -82, -25, 6.5, 23),
        ("Tower_E_Mid", 82, -25, 6.5, 23),
        ("Tower_W_North", -82, 45, 6.5, 24),
        ("Tower_E_North", 82, 45, 6.5, 24),
    ]
    for i, (name, x, y, r, h) in enumerate(tower_specs):
        tower(name, x, y, m, radius=r, height=h, seed=20 + i)

    # gatehouse group at local origin, then place at gate
    gate_root = empty_root("GATEHOUSE_ROOT", COL_GATE)
    gate_objs = build_gatehouse(m, gate_root)
    gate_root.location = (0, GATE_Y, 0)

    # gate-side barracks, street houses, outer breastwork
    build_gate_district(m)

    # main street
    axis_objs = build_main_axis(m)

    # sanctuary group at local origin, then place
    sanct_root = empty_root("SANCTUARY_ROOT", COL_SANCT)
    sanct_objs = build_sanctuary(m, sanct_root)
    sanct_root.location = (0, SANCT_Y, 0)

    # crystal spires: west cluster and north-west cluster
    crystal_roots = []
    for i, (loc, variant) in enumerate([
        ((-55, 28, 0.0), 0),
        ((-63, 58, 0.0), 1),
        ((58, 62, 0.0), 1),
    ]):
        root = empty_root("CRYSTAL_CLUSTER_%d_ROOT" % i, COL_CRYSTAL)
        objs = build_crystal_cluster(m, root, variant=variant)
        root.location = loc
        root.rotation_euler.z = RND.uniform(-0.4, 0.4)
        crystal_roots.append(root)

    # king + fused wall module, local origin at north wall center
    king_root = empty_root("KING_WALL_FUSION_ROOT", COL_KING)
    king_objs, king_wall_objs = build_king_fusion(m, king_root)
    king_root.location = (0, 0, 0)

    build_worshippers(m)
    build_harbor(m)
    build_cracks_and_rubble(m)
    build_distant_landscape(m)

    # a few extra crystals on wall corners
    for i, (x, y) in enumerate([(-40, 92), (42, 92), (-76, -70), (76, -70)]):
        crystal("WallCrystal_%d" % i, (x, y, WALL_H + 0.5),
                0.8, 5.5, m["ice"], vertices=5,
                tilt=(0.15, 0.1, 0), col=COL_CRYSTAL, seed=1500 + i)

    # convert curve tubes (chains, ropes, cracks) to meshes
    curve_objs = [o for o in bpy.data.objects if o.type == "CURVE"]
    if curve_objs:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in curve_objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = curve_objs[0]
        bpy.ops.object.convert(target="MESH")
        for ob in bpy.context.selected_objects:
            ob["uv_mode"] = "cube"

    # final UV projection for everything tagged cube
    finalize_uvs()
    triangulate_meshes([o for o in bpy.data.objects if o.type == "MESH"])

    # give the character a non-overlapping baked UV atlas
    king_objs = bake_king_all(king_objs, king_root)

    # save inspectable blend before merging/export
    blend_path = ROOT / "source" / "blender" / f"yongdong_{version}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    all_mesh = [o for o in bpy.data.objects if o.type == "MESH"]
    stats = compute_stats(all_mesh)
    stats["version"] = version
    stats["city_bounds_m"] = city_bounds(all_mesh)
    stats["materials"] = sorted({slot.material.name for o in all_mesh
                                 for slot in o.material_slots if slot.material})

    # export module GLBs before joining.  Selection includes mesh objects only;
    # roots at origin ensure the exported module is centered on its own anchor.
    models = ROOT / "godot" / "assets" / "models"
    placed_roots = [(gate_root, (0, GATE_Y, 0)),
                    (sanct_root, (0, SANCT_Y, 0)),
                    (king_root, (0, NORTH_Y, 0))]
    for root, _loc in placed_roots:
        root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    export_glb(models / "king_wall_fusion.glb", king_objs + king_wall_objs)
    export_glb(models / "king_character.glb", king_objs)
    export_glb(models / "kit_gatehouse.glb", gate_objs)
    export_glb(models / "kit_sanctuary.glb", sanct_objs)
    for root, loc in placed_roots:
        root.location = loc
    bpy.context.view_layer.update()

    # full merged city
    joined = join_mesh_objects(all_mesh, "YongdongCity")
    export_glb(models / "yongdong_city.glb", [joined])

    # also save a post-export blend with the merged city
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / "source" / "blender" / f"yongdong_{version}_merged.blend"))

    out_stats = ROOT / "artifacts" / "asset_stats.json"
    out_stats.parent.mkdir(parents=True, exist_ok=True)
    out_stats.write_text(json.dumps(stats, indent=2, ensure_ascii=False))
    print("STATS", json.dumps({k: v for k, v in stats.items()
                              if k not in ("materials", "city_bounds_m")},
                             ensure_ascii=False))
    return stats


def compute_stats(objects):
    tris = 0
    verts = 0
    for ob in objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        verts += len(me.vertices)
        for p in me.polygons:
            tris += max(0, len(p.vertices) - 2)
    return {"triangles": int(tris), "vertices": int(verts),
            "mesh_objects": len(objects)}


def city_bounds(objects):
    mins = [1e9] * 3
    maxs = [-1e9] * 3
    for ob in objects:
        if ob.type != "MESH":
            continue
        for corner in ob.bound_box:
            p = ob.matrix_world @ Vector(corner)
            for i in range(3):
                mins[i] = min(mins[i], p[i])
                maxs[i] = max(maxs[i], p[i])
    return {"min": [round(v, 2) for v in mins],
            "max": [round(v, 2) for v in maxs],
            "size": [round(maxs[i] - mins[i], 2) for i in range(3)]}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    return ap.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    build(args.version)
