#!/usr/bin/env python3
"""Dump node identifiers, socket identifiers and enum values from the running Blender.

Use it before writing node code for a Blender version you have not probed.

    blender -b --python-exit-code 1 --python probe_blender_nodes.py -- --out nodes.json
    blender -b --python probe_blender_nodes.py -- --node ShaderNodeMix
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import bpy
except ImportError:
    bpy = None

DEFAULT_NODES = (
    "ShaderNodeOutputMaterial ShaderNodeBsdfPrincipled ShaderNodeEmission ShaderNodeBsdfTransparent "
    "ShaderNodeMixShader ShaderNodeAddShader ShaderNodeFresnel ShaderNodeLayerWeight ShaderNodeNewGeometry "
    "ShaderNodeTexCoord ShaderNodeUVMap ShaderNodeMapping ShaderNodeVectorTransform ShaderNodeAttribute "
    "ShaderNodeMath ShaderNodeVectorMath ShaderNodeMix ShaderNodeMapRange ShaderNodeValToRGB "
    "ShaderNodeSeparateXYZ ShaderNodeCombineXYZ ShaderNodeSeparateColor ShaderNodeCombineColor "
    "ShaderNodeTexImage ShaderNodeTexNoise ShaderNodeValue ShaderNodeRGB ShaderNodeRGBToBW "
    "ShaderNodeShaderToRGB ShaderNodeOutputAOV ShaderNodeGroup"
).split()
ENUMS = ("operation", "data_type", "blend_type", "vector_type", "interpolation_type", "attribute_type",
         "convert_from", "convert_to")


def describe(tree, idname: str) -> dict:
    node = tree.nodes.new(idname)
    info = {
        "inputs": [{"identifier": s.identifier, "name": s.name, "type": s.type, "enabled": s.enabled} for s in node.inputs],
        "outputs": [{"identifier": s.identifier, "name": s.name, "type": s.type} for s in node.outputs],
        "enums": {},
    }
    for prop in ENUMS:
        if prop in node.bl_rna.properties:
            info["enums"][prop] = [item.identifier for item in node.bl_rna.properties[prop].enum_items]
    tree.nodes.remove(node)
    return info


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--node", action="append", help="node idname (repeatable); default: a common set")
    parser.add_argument("--out", type=Path, help="write JSON here instead of printing")
    args = parser.parse_args(argv)
    if bpy is None:
        print("error: run this inside Blender", file=sys.stderr)
        return 2
    tree = bpy.data.node_groups.new("probe", "ShaderNodeTree")
    result = {"blender": bpy.app.version_string, "nodes": {}}
    for idname in args.node or DEFAULT_NODES:
        try:
            result["nodes"][idname] = describe(tree, idname)
        except RuntimeError as problem:
            result["nodes"][idname] = {"error": str(problem)}
    text = json.dumps(result, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out.name}")
    else:
        print(text)
    return 1 if any("error" in n for n in result["nodes"].values()) else 0


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
