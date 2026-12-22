#!/usr/bin/env python3
"""Check that the Blender node rim, the Layer Weight node and the analytic formula agree.

Renders an orthographic unit sphere with Emission = factor and the Raw view transform, samples the
image along the horizontal radius and writes the measurements as JSON.

    blender -b -t 4 --python-exit-code 1 --python blender_parity.py -- --out parity.json
"""
import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import blender_nodes as bn  # noqa: E402

SIZE = 241          # odd, so one pixel centre is exactly on the sphere's centre
VIEW = 2.41         # orthographic width in units: one pixel is 0.01
RADII = (0.0, 0.5, 0.8, 0.95)
POWER = 3.0


def render(build) -> list:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1.0)
    bpy.ops.object.shade_smooth()
    material, tree, output = bn.new_material("measure")
    emission = bn.add(tree, "ShaderNodeEmission", inputs={"Color": build(tree), "Strength": 1.0})
    tree.links.new(bn.out(emission), bn.socket(output.inputs, "Surface"))
    bpy.context.object.data.materials.append(material)
    camera = bpy.data.cameras.new("camera")
    camera.type, camera.ortho_scale = "ORTHO", VIEW
    holder = bpy.data.objects.new("camera", camera)
    holder.location, holder.rotation_euler = (0.0, -5.0, 0.0), (math.pi / 2, 0.0, 0.0)
    scene.collection.objects.link(holder)
    scene.camera = holder
    scene.render.filter_size = 0.01       # sample at the pixel centre
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "m.png"
        bn.render_still(scene, path, 16, (SIZE, SIZE), "Raw")
        image = bpy.data.images.load(str(path))
        image.colorspace_settings.name = "Non-Color"
        pixels = list(image.pixels)
    centre = SIZE // 2
    return [pixels[(centre * SIZE + centre + round(r * 100)) * image.channels] for r in RADII]


def layer_weight(tree):
    node = bn.add(tree, "ShaderNodeLayerWeight", inputs={"Blend": 0.5})
    return bn.out(node, "Facing")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Measure rim factors in Blender.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    cosines = [math.sqrt(1 - r * r) for r in RADII]
    result = {
        "blender": bpy.app.version_string,
        "radius": list(RADII),
        "expected_rim": [round((1 - c) ** POWER, 4) for c in cosines],
        "node_rim": [round(v, 4) for v in render(lambda tree: bn.rim_factor(tree, POWER))],
        "expected_one_minus_ndotv": [round(1 - c, 4) for c in cosines],
        "layer_weight_facing_blend_0_5": [round(v, 4) for v in render(layer_weight)],
    }
    result["max_error_rim"] = round(max(abs(a - b) for a, b in zip(result["expected_rim"], result["node_rim"])), 4)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["max_error_rim"] <= 0.01 else 1


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
