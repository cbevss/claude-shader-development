"""Run inside Blender by test_blender.py: helpers build, drivers animate, bad sockets raise."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import blender_nodes as bn  # noqa: E402

material, tree, output = bn.new_material("check")
bpy.ops.mesh.primitive_plane_add()                       # drivers on an unused material are not evaluated
bpy.context.object.data.materials.append(material)
uv = bn.scrolling_uv(tree, speed=(0.25, 0.5), fps=24.0)
colour = bn.gradient_map(tree, bn.rim_factor(tree), [(0.0, "#000000"), (0.5, "#808080"), (1.0, "#ffffff")])
group = bn.rim_group()
bn.arrange(tree)

values = []
for frame in (24, 48):
    bpy.context.scene.frame_set(frame)
    evaluated = material.evaluated_get(bpy.context.evaluated_depsgraph_get())
    location = evaluated.node_tree.nodes[uv.node.name].inputs["Location"].default_value
    values.append((round(location[0], 4), round(location[1], 4)))
assert values == [(0.25, 0.5), (0.5, 1.0)], values

ramp = colour.node.color_ramp
assert len(ramp.elements) == 3 and abs(ramp.elements[1].color[0] - 0.215861) < 1e-4
assert sorted(s.name for s in group.interface.items_tree) == ["Power", "Rim"]
mix = bn.add(tree, "ShaderNodeMix", data_type="RGBA")
assert bn.socket(mix.inputs, "A_Color").type == "RGBA"
try:
    bn.socket(mix.inputs, "Color1")
except KeyError:
    pass
else:
    raise AssertionError("unknown socket did not raise")
print("BLENDER_CHECK_OK", values)
