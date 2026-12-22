"""Regression: blender -b --factory-startup -P source/blender/test_king_bake.py."""
import sys
import tempfile
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_helpers as helpers
import build_yongdong as builder

assert helpers.TEX == helpers.ROOT / "godot" / "assets" / "textures"
assert builder.TEX == helpers.TEX
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("M_Snow")
mat.use_nodes = True
shader = mat.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = (0.8, 0.9, 1.0, 1.0)
surface = mat.node_tree.nodes.get("Material Output").inputs["Surface"]
before = len(mat.node_tree.nodes)
bpy.ops.mesh.primitive_cube_add()
king = bpy.context.object
king.name = "KingTest"
king.data.materials.append(mat)
bpy.ops.mesh.primitive_cube_add(location=(5, 0, 0))
environment = bpy.context.object
environment.name = "EnvironmentTest"
environment.data.materials.append(mat)
root = helpers.empty_root("KingRoot")
with tempfile.TemporaryDirectory() as tmp:
    builder.TEX = Path(tmp)
    result = builder.bake_king_all([king], root)
    assert (Path(tmp) / "king_atlas_basecolor.png").is_file()
    assert result[0].data.materials[0].name.startswith("M_KingAtlas_")
assert environment.data.materials[0] == mat
assert surface.links[0].from_node == shader
assert len(mat.node_tree.nodes) == before
assert not environment.hide_render
assert not any(m.name.startswith("M_Snow.") for m in bpy.data.materials)
print("KING BAKE REGRESSION PASS")
