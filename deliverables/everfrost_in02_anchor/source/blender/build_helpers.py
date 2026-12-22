"""Reusable Blender construction helpers for the Yongdong level.

Conventions: 1 Blender unit = 1 m, Z up, city north = +Y.
All architecture uses world-scale box-projected UVs (4 m tile), except
explicitly authored unique UVs (banners, rune ring, terrain).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "godot" / "assets" / "textures"


# ---------------------------------------------------------------------------
# collections / object basics
# ---------------------------------------------------------------------------

def get_collection(name: str):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def move_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def uv_size_for(mat):
    n = mat.name if mat is not None else ""
    if "KingArmor" in n:
        return 4.0
    if "ColdIron" in n or "DarkIron" in n:
        return 2.6
    if "IceBrick" in n:
        return 6.0
    if "Paving" in n:
        return 5.0
    if "Snow" in n:
        return 9.0
    if "GlacierIce" in n or "FaceIce" in n:
        return 6.5
    if "FrozenWood" in n:
        return 3.2
    if "OathBand" in n:
        return 5.0
    return 4.0


def mesh_obj(name, verts, faces, mat=None, col=None, smooth=False,
             uv_mode="cube"):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    ob["uv_mode"] = uv_mode
    ob["uv_size"] = uv_size_for(mat)
    return ob


def empty_root(name: str, col=None):
    ob = bpy.data.objects.new(name, None)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 3.0
    return ob


def attach(root, *objects):
    if root is None:
        return
    for ob in objects:
        if ob is not None:
            ob.parent = root


def apply_modifier(obj, mod):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def add_bevel(obj, width: float, segments: int = 2, weighted: bool = True):
    if width <= 0:
        return None
    if obj.type != "MESH":
        return None
    dims = obj.dimensions
    limit = min(dims.x, dims.y, dims.z) * 0.45
    width = min(width, max(0.001, limit))
    mod = obj.modifiers.new("Edge bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    try:
        mod.harden_normals = True
    except Exception:
        pass
    if weighted:
        wn = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.weight = 40
    return mod


def box(name, loc, dims, mat, bevel=0.06, rot=(0.0, 0.0, 0.0),
        col=None, uv_mode="cube", segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    # scale mesh data directly so object scale stays 1
    for v in ob.data.vertices:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    ob.rotation_euler = rot
    if mat:
        ob.data.materials.append(mat)
    if col:
        move_to_collection(ob, col)
    ob["uv_mode"] = uv_mode
    ob["uv_size"] = uv_size_for(mat)
    if bevel > 0:
        add_bevel(ob, bevel, segments)
    return ob


def oriented_box(name, p1, p2, width, depth, mat, bevel=0.05, col=None,
                 roll_up=Vector((0, 0, 1))):
    """Box whose local Z axis runs from p1 to p2."""
    p1, p2 = Vector(p1), Vector(p2)
    direction = (p2 - p1)
    length = direction.length
    if length < 1e-5:
        return None
    mid = (p1 + p2) * 0.5
    ob = box(name, mid, (width, depth, length), mat, bevel=bevel, col=col)
    q = direction.normalized().to_track_quat("Z", "Y")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    return ob


def cylinder(name, loc, radius, depth, mat, vertices=16, radius_top=None,
             bevel=0.05, rot=(0, 0, 0), col=None, smooth=True):
    if radius_top is None:
        radius_top = radius
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius, radius2=radius_top,
        depth=depth, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    if mat:
        ob.data.materials.append(mat)
    if col:
        move_to_collection(ob, col)
    ob["uv_mode"] = "cube"
    ob["uv_size"] = uv_size_for(mat)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if bevel > 0:
        add_bevel(ob, bevel, 2)
    return ob


def limb(name, p1, p2, r1, r2, mat, vertices=10, bevel=0.06, col=None):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    ob = cylinder(name, (p1 + p2) * 0.5, r1, d.length, mat,
                  vertices=vertices, radius_top=r2, bevel=bevel, col=col)
    q = d.normalized().to_track_quat("Z", "Y")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    return ob


def ico(name, loc, scale, mat, subdivisions=2, col=None, noise=0.0,
        seed=0, smooth=True):
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=subdivisions, radius=1.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    rng = random.Random(seed)
    if noise > 0:
        # deterministic per-vertex radial perturbation
        for i, v in enumerate(ob.data.vertices):
            f = 1.0 + noise * (
                math.sin(v.co.x * 5.1 + seed) * 0.4
                + math.sin(v.co.y * 7.3 + i * 0.37) * 0.3
                + math.sin(v.co.z * 6.7 + seed * 2.1) * 0.3)
            v.co *= f
    ob.scale = scale
    if mat:
        ob.data.materials.append(mat)
    if col:
        move_to_collection(ob, col)
    ob["uv_mode"] = "cube"
    ob["uv_size"] = uv_size_for(mat)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def tube_curve(name, points, radius, mat, col=None, resolution=2):
    cu = bpy.data.curves.new(name + "_curve", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = resolution
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    spl = cu.splines.new("POLY")
    spl.points.add(len(points) - 1)
    for p, co in zip(spl.points, points):
        p.co = (co[0], co[1], co[2], 1.0)
    ob = bpy.data.objects.new(name, cu)
    (col or bpy.context.scene.collection).objects.link(ob)
    cu.materials.append(mat)
    return ob


def crystal(name, loc, radius, height, mat, vertices=6, tilt=(0, 0, 0),
            col=None, seed=0):
    rng = random.Random(seed)
    verts = []
    # bottom ring, shoulder ring, tip
    for i in range(vertices):
        a = 2 * math.pi * i / vertices
        r = radius * (0.82 + 0.18 * rng.random())
        verts.append((math.cos(a) * r, math.sin(a) * r, 0.0))
    for i in range(vertices):
        a = 2 * math.pi * i / vertices + 0.08
        r = radius * (0.72 + 0.16 * rng.random())
        verts.append((math.cos(a) * r, math.sin(a) * r, height * (0.68 + 0.06 * rng.random())))
    verts.append((radius * 0.10, -radius * 0.08, height))
    tip = len(verts) - 1
    faces = []
    faces.append(tuple(reversed(range(vertices))))
    for i in range(vertices):
        j = (i + 1) % vertices
        faces.append((i, j, vertices + j, vertices + i))
        faces.append((vertices + i, vertices + j, tip))
    ob = mesh_obj(name, verts, faces, mat, col=col, smooth=False)
    ob.location = loc
    ob.rotation_euler = tilt
    return ob


def loft(name, rings, segments, mat, col=None, smooth=True, cap=True):
    """rings: iterable of (z, cy, rx, ry). Elliptical rings along Z."""
    verts = []
    for z, cy, rx, ry in rings:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((math.cos(a) * rx, cy + math.sin(a) * ry, z))
    faces = []
    for r in range(len(rings) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            a = r * segments + i
            b = r * segments + j
            c = (r + 1) * segments + j
            d = (r + 1) * segments + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(reversed(range(segments))))
        base = (len(rings) - 1) * segments
        faces.append(tuple(base + i for i in range(segments)))
    return mesh_obj(name, verts, faces, mat, col=col, smooth=smooth)


def ring_plane(name, inner_r, outer_r, z, mat, col=None, segments=128,
               uv_radius=None, center=(0, 0)):
    cx, cy = center
    verts = []
    uvs = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        verts.append((cx + ca * inner_r, cy + sa * inner_r, z))
        verts.append((cx + ca * outer_r, cy + sa * outer_r, z))
        ur = uv_radius if uv_radius else outer_r
        uvs.append((0.5 + ca * inner_r / (2 * ur), 0.5 + sa * inner_r / (2 * ur)))
        uvs.append((0.5 + ca * outer_r / (2 * ur), 0.5 + sa * outer_r / (2 * ur)))
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    ob = mesh_obj(name, verts, faces, mat, col=col, smooth=False,
                  uv_mode="custom")
    uv = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uv.data[li].uv = uvs[vi]
    return ob


def plane(name, center, size_x, size_y, mat, col=None, uv=(1, 1),
          rot=(0, 0, 0), uv_mode="custom"):
    cx, cy, cz = center
    sx, sy = size_x / 2, size_y / 2
    verts = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)]
    faces = [(0, 1, 2, 3)]
    ob = mesh_obj(name, verts, faces, mat, col=col, smooth=False,
                  uv_mode=uv_mode)
    ob.location = center
    ob.rotation_euler = rot
    uv_layer = ob.data.uv_layers.new(name="UVMap")
    coords = [(0, 0), (uv[0], 0), (uv[0], uv[1]), (0, uv[1])]
    for poly in ob.data.polygons:
        for li, co in zip(poly.loop_indices, coords):
            uv_layer.data[li].uv = co
    return ob


def inscription_band(name, p1, p2, z, height, mat, col=None, repeat=8.0,
                     outward=1.0):
    """Vertical plane strip following a wall; U repeats every `repeat` m."""
    p1, p2 = Vector(p1), Vector(p2)
    delta = p2 - p1
    length = delta.length
    mid = (p1 + p2) * 0.5
    angle = math.atan2(delta.y, delta.x)
    # local plane X along wall, local Y = Z, normal local +Z.
    # rotate about Z so local X follows wall; tilt plane from XY to XZ.
    ob = plane(name, (mid.x, mid.y, z), length, height, mat, col=col,
               uv=(length / repeat, 1), rot=(math.pi / 2, 0, angle),
               uv_mode="custom")
    # plane local normal +Z; after X+90 rotation, normal points -Y.
    # Offset slightly perpendicular to avoid z-fighting.
    normal = Vector((-delta.y, delta.x, 0)).normalized() * 0.06 * outward
    ob.location += normal
    return ob


# ---------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------

_IMAGE_CACHE = {}
_MAT_CACHE = {}


def _load_image(filename: str, colorspace: str):
    key = (filename, colorspace)
    if key in _IMAGE_CACHE:
        return _IMAGE_CACHE[key]
    path = TEX / filename
    img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    _IMAGE_CACHE[key] = img
    return img


def pbr_material(name: str, tex_prefix: str | None = None,
                 base_color=(0.5, 0.6, 0.66, 1), metallic=0.0,
                 roughness=0.5, emission=None, emission_strength=0.0,
                 normal_strength=0.8, double_sided=False,
                 roughness_factor=1.0):
    if name in _MAT_CACHE:
        return _MAT_CACHE[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = base_color
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    if tex_prefix:
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        uv.location = (-900, 100)

        base_path = f"{tex_prefix}_basecolor.png"
        if (TEX / base_path).exists():
            img = _load_image(base_path, "sRGB")
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-650, 300)
            links.new(uv.outputs["UV"], tex.inputs["Vector"])
            links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

        rough_path = f"{tex_prefix}_roughness.png"
        if (TEX / rough_path).exists():
            img = _load_image(rough_path, "Non-Color")
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-650, -40)
            links.new(uv.outputs["UV"], tex.inputs["Vector"])
            if roughness_factor != 1.0:
                mult = nodes.new("ShaderNodeMath")
                mult.operation = "MULTIPLY"
                mult.inputs[1].default_value = roughness_factor
                links.new(tex.outputs["Color"], mult.inputs[0])
                links.new(mult.outputs[0], bsdf.inputs["Roughness"])
            else:
                links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])

        metal_path = f"{tex_prefix}_metallic.png"
        if (TEX / metal_path).exists():
            img = _load_image(metal_path, "Non-Color")
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-650, -340)
            links.new(uv.outputs["UV"], tex.inputs["Vector"])
            links.new(tex.outputs["Color"], bsdf.inputs["Metallic"])

        normal_path = f"{tex_prefix}_normal.png"
        if (TEX / normal_path).exists():
            img = _load_image(normal_path, "Non-Color")
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-650, -620)
            nm = nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = normal_strength
            nm.location = (-300, -500)
            links.new(uv.outputs["UV"], tex.inputs["Vector"])
            links.new(tex.outputs["Color"], nm.inputs["Color"])
            links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

        emit_path = f"{tex_prefix}_emission.png"
        if emission_strength > 0 and (TEX / emit_path).exists():
            img = _load_image(emit_path, "sRGB")
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-650, -880)
            links.new(uv.outputs["UV"], tex.inputs["Vector"])
            links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    if emission is not None and not tex_prefix:
        emission_rgba = tuple(emission)
        if len(emission_rgba) == 3:
            emission_rgba = emission_rgba + (1.0,)
        bsdf.inputs["Emission Color"].default_value = emission_rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if double_sided:
        try:
            mat.use_backface_culling = False
        except Exception:
            pass
    _MAT_CACHE[name] = mat
    return mat


# ---------------------------------------------------------------------------
# UV finalisation
# ---------------------------------------------------------------------------

def finalize_uvs(objects=None, cube_size=4.0):
    """Cube-project objects in batches grouped by world-space texel scale."""
    if objects is None:
        objects = [o for o in bpy.data.objects if o.type == "MESH"]
    targets = [o for o in objects if o.type == "MESH"
               and o.get("uv_mode", "cube") == "cube"]
    groups = {}
    for ob in targets:
        size = float(ob.get("uv_size", cube_size))
        groups.setdefault(round(size, 3), []).append(ob)
    for size, batch in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for ob in batch:
            ob.select_set(True)
        active = batch[0]
        bpy.context.view_layer.objects.active = active
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        try:
            bpy.ops.uv.cube_project(cube_size=size, correct_aspect=True)
        except Exception as exc:
            print("cube_project batch failed:", size, exc)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")


def triangulate_meshes(objects):
    """Triangulate n-gons so glTF tangent generation and Godot import are clean."""
    import bmesh
    count = 0
    for ob in objects:
        if ob is None or ob.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        if any(len(f.verts) > 4 for f in bm.faces):
            bmesh.ops.triangulate(bm, faces=bm.faces[:],
                                  quad_method="BEAUTY", ngon_method="BEAUTY")
            bm.to_mesh(ob.data)
            ob.data.update()
            count += 1
        bm.free()
    print("triangulated", count, "meshes")


# ---------------------------------------------------------------------------
# export / cleanup
# ---------------------------------------------------------------------------

def select_only(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        if ob and ob.name in bpy.data.objects:
            ob.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = objects[0]


def export_glb(filepath, objects, apply_modifiers=True):
    filepath = str(filepath)
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    select_only(objects)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=apply_modifiers,
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_cameras=False,
        export_lights=False,
        export_extras=True,
    )
    print(f"exported {filepath} ({len(objects)} objects)")


def join_mesh_objects(objects, name="YongdongCity"):
    """Apply modifiers, clear parents, join all meshes into one multi-material mesh."""
    mesh_objs = [o for o in objects if o and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in mesh_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    # apply all modifiers via conversion in one operation
    try:
        bpy.ops.object.convert(target="MESH")
    except Exception as exc:
        print("convert failed:", exc)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in mesh_objs:
        if ob.name in bpy.data.objects:
            ob.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects.get(mesh_objs[0].name)
    try:
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    except Exception:
        pass
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = name
    joined.data.name = name + "_mesh"
    return joined


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.images, bpy.data.collections):
        for item in list(block):
            if item.users == 0:
                block.remove(item)
    _MAT_CACHE.clear()
    _IMAGE_CACHE.clear()
