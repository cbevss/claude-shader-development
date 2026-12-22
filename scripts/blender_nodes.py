#!/usr/bin/env python3
"""Build shader node trees from Python: helpers for import, plus a small demo renderer.

Import from your own Blender script:

    sys.path.insert(0, str(skill_dir / "scripts"))
    import blender_nodes as bn
    material, tree, output = bn.new_material("Rim")
    rim = bn.rim_factor(tree, power=3.0)

Or run the demo (a rim-lit, gradient-mapped torus) in background mode:

    blender -b -t 4 --python-exit-code 1 --python blender_nodes.py -- --out rim.png

Sockets are addressed by IDENTIFIER, not by display name: the Mix node has ten inputs sharing the
names Factor, A and B, and a name lookup returns the first one, usually the wrong type.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from colour_math import hex_to_linear  # noqa: E402

try:
    import bpy
except ImportError:  # importable for --help and tests outside Blender
    bpy = None


def socket(collection, identifier: str):
    """Return the socket with this identifier or raise an error that lists what exists."""
    for item in collection:
        if item.identifier == identifier:
            return item
    raise KeyError(f"no socket {identifier!r}; available: {[s.identifier for s in collection]}")


def add(tree, idname: str, inputs: dict | None = None, location=None, **properties):
    """Create a node. Properties are set first because they change which sockets are active."""
    node = tree.nodes.new(idname)
    for key, value in properties.items():
        setattr(node, key, value)
    for identifier, value in (inputs or {}).items():
        target = socket(node.inputs, identifier)
        if hasattr(value, "is_output"):
            tree.links.new(value, target)
        else:
            target.default_value = value
    if location is not None:
        node.location = location
    return node


def out(node, identifier: str | None = None):
    if identifier is None:
        return next(s for s in node.outputs if s.enabled)
    return socket(node.outputs, identifier)


def rgba(hex_colour: str):
    """sRGB hex to the linear RGBA tuple that colour sockets and colour ramps expect."""
    return (*hex_to_linear(hex_colour), 1.0)


def new_material(name: str):
    """A material with an empty tree and only the output node."""
    material = bpy.data.materials.new(name)
    if material.node_tree is None:        # Blender 4.x; 5.x materials always have a tree
        material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = add(tree, "ShaderNodeOutputMaterial")
    return material, tree, output


def rim_factor(tree, power: float = 3.0):
    """(1 - N.V) ** power from Geometry Normal and Incoming: the same formula as the GLSL examples."""
    geometry = add(tree, "ShaderNodeNewGeometry")
    dot = add(tree, "ShaderNodeVectorMath", operation="DOT_PRODUCT",
              inputs={"Vector": out(geometry, "Normal"), "Vector_001": out(geometry, "Incoming")})
    inverse = add(tree, "ShaderNodeMath", operation="SUBTRACT", use_clamp=True,
                  inputs={"Value": 1.0, "Value_001": out(dot, "Value")})
    shaped = add(tree, "ShaderNodeMath", operation="POWER",
                 inputs={"Value": out(inverse), "Value_001": power})
    return out(shaped)


def gradient_map(tree, factor, stops: list[tuple[float, str]], interpolation: str = "LINEAR"):
    """Colour Ramp driven by `factor`. stops = [(position, "#rrggbb"), ...], at least two."""
    if len(stops) < 2:
        raise ValueError("a gradient needs at least two stops")
    node = add(tree, "ShaderNodeValToRGB", inputs={"Fac": factor})
    ramp = node.color_ramp
    ramp.interpolation = interpolation
    ordered = sorted(stops)
    ramp.elements[0].position, ramp.elements[1].position = ordered[0][0], ordered[-1][0]
    ramp.elements[0].color, ramp.elements[1].color = rgba(ordered[0][1]), rgba(ordered[-1][1])
    for position, colour in ordered[1:-1]:
        ramp.elements.new(position).color = rgba(colour)
    return out(node, "Color")


def scrolling_uv(tree, speed=(0.1, 0.0), fps: float = 24.0, scale=(1.0, 1.0)):
    """UV -> Mapping with a driver on Location. Simple expressions run without Python auto-execution."""
    coordinates = add(tree, "ShaderNodeTexCoord")
    mapping = add(tree, "ShaderNodeMapping", inputs={"Vector": out(coordinates, "UV"),
                                                    "Scale": (scale[0], scale[1], 1.0)})
    location = socket(mapping.inputs, "Location")
    for axis in (0, 1):
        driver = location.driver_add("default_value", axis).driver
        driver.expression = f"frame / {fps} * {speed[axis]}"
    return out(mapping, "Vector")


def rim_group(name: str = "Rim Factor"):
    """A reusable node group with a Power input, built through the interface API (Blender 4.0+)."""
    group = bpy.data.node_groups.new(name, "ShaderNodeTree")
    power = group.interface.new_socket(name="Power", in_out="INPUT", socket_type="NodeSocketFloat")
    power.default_value, power.min_value, power.max_value = 3.0, 0.1, 16.0
    group.interface.new_socket(name="Rim", in_out="OUTPUT", socket_type="NodeSocketFloat")
    group_input = add(group, "NodeGroupInput", location=(-800, 0))
    group_output = add(group, "NodeGroupOutput", location=(200, 0))
    result = rim_factor(group)
    exponent = result.node.inputs[1]
    group.links.new(group_input.outputs["Power"], exponent)
    group.links.new(result, group_output.inputs["Rim"])
    return group


def arrange(tree, spacing: float = 220.0) -> None:
    """Left-to-right layout by dependency depth, so a generated tree is readable in the editor."""
    depth: dict = {}

    def measure(node) -> int:
        if node.name not in depth:
            depth[node.name] = 0
            feeds = [l.to_node for l in tree.links if l.from_node == node]
            depth[node.name] = 1 + max((measure(n) for n in feeds), default=-1)
        return depth[node.name]

    rows: dict = {}
    for node in tree.nodes:
        column = measure(node)
        node.location = (-column * spacing, -rows.get(column, 0) * spacing)
        rows[column] = rows.get(column, 0) + 1


def demo(out_path: Path, samples: int, size: tuple[int, int]) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.38, major_segments=128, minor_segments=48,
                                     rotation=(0.9, 0.2, 0.0))
    torus = bpy.context.object
    bpy.ops.object.shade_smooth()
    material, tree, output = new_material("RimGradient")
    group = add(tree, "ShaderNodeGroup", node_tree=rim_group())
    group.inputs["Power"].default_value = 2.0
    colour = gradient_map(tree, group.outputs["Rim"], [(0.0, "#070a12"), (0.45, "#1f4f9a"), (1.0, "#d8f0ff")])
    emission = add(tree, "ShaderNodeEmission", inputs={"Color": colour, "Strength": 1.6})
    tree.links.new(out(emission), socket(output.inputs, "Surface"))
    arrange(tree)
    torus.data.materials.append(material)

    camera = bpy.data.cameras.new("camera")
    camera.lens = 70
    camera_object = bpy.data.objects.new("camera", camera)
    camera_object.location = (0.0, -8.0, 0.0)
    camera_object.rotation_euler = (1.5707963, 0.0, 0.0)
    scene.collection.objects.link(camera_object)
    scene.camera = camera_object
    world = bpy.data.worlds.new("black")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.0006, 0.0009, 0.0024, 1.0)
    render_still(scene, out_path, samples, size, "AgX")


def render_still(scene, out_path: Path, samples: int, size: tuple[int, int], view_transform: str) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.seed = 0
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = view_transform
    scene.view_settings.look = "None"
    scene.render.dither_intensity = 0.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(out_path.resolve())
    bpy.ops.render.render(write_still=True)


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="PNG to write")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--size", default="640x480")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    if bpy is None:
        sys.exit("error: run this inside Blender: blender -b --python blender_nodes.py -- --out rim.png")
    width, height = (int(x) for x in args.size.split("x"))
    demo(args.out, args.samples, (width, height))
    print(f"wrote {args.out.name}")
