# Blender shader node trees from Python (5.3.1)

All identifiers below were read from a running 5.3.1 with `scripts/probe_blender_nodes.py`.

## Basics

```python
mat = bpy.data.materials.new("m")
tree = mat.node_tree              # exists already in 5.x; use_nodes is deprecated (removal expected in 6.0)
tree.nodes.clear()
node = tree.nodes.new("ShaderNodeEmission")
tree.links.new(node.outputs["Emission"], out_node.inputs["Surface"])
```

Set enum properties (`operation`, `data_type`) before connecting: they change which sockets are enabled.

## Identifiers that trip people up

| Node | Inputs (identifier) | Outputs |
|---|---|---|
| `ShaderNodeMix` | `Factor_Float`, `Factor_Vector`, `A_Float`, `B_Float`, `A_Vector`, `B_Vector`, `A_Color`, `B_Color`, `A_Rotation`, `B_Rotation` | `Result_Float`, `Result_Vector`, `Result_Color`, `Result_Rotation` |
| `ShaderNodeMath` | `Value`, `Value_001`, `Value_002` | `Value` |
| `ShaderNodeVectorMath` | `Vector`, `Vector_001`, `Vector_002`, `Scale` | `Vector`, `Value` |
| `ShaderNodeMixShader` | `Fac`, `Shader`, `Shader_001` | `Shader` |
| `ShaderNodeValToRGB` | `Fac` | `Color`, `Alpha` |
| `ShaderNodeLayerWeight` | `Blend`, `Normal` | `Fresnel`, `Facing` |
| `ShaderNodeFresnel` | `IOR`, `Normal` | `Fac` |
| `ShaderNodeNewGeometry` | | `Position`, `Normal`, `Incoming`, `Backfacing`, ... |
| `ShaderNodeTexNoise` | `Vector`, `W`, `Scale`, `Detail`, `Roughness`, `Lacunarity`, `Offset`, `Gain`, `Distortion` | `Fac`, `Color` |

`ShaderNodeMixRGB` still exists but prefer `ShaderNodeMix` with `data_type="RGBA"`.

## Rim

`Geometry.Normal` dot `Geometry.Incoming` is N·V (both world space; Incoming points towards the viewer). Subtract from 1, then Power. Measured in Cycles on an orthographic sphere at radii 0, 0.5, 0.8, 0.95 with p = 3: maximum error 0.0015, within 8-bit rounding.

`Layer Weight > Facing` at Blend 0.5 measured equal to `1 - N·V` (0 facing the camera, towards 1 at the edge). Blend reshapes the curve; use the explicit maths when it must match a GLSL version.

`Fresnel` and `Layer Weight > Fresnel` are dielectric reflectance driven by IOR, for mixing shaders, not for a stylised rim.

## Colour

Colour sockets and ramp elements take **linear** values. Convert hex with the sRGB decode (`blender_nodes.rgba`). Image textures carry their own colour space: data maps must be `Non-Color`. The view transform (AgX by default) changes emission colours on screen; set `Standard` to show authored colours, `Raw` to measure.

## Node groups

```python
group = bpy.data.node_groups.new("Rim", "ShaderNodeTree")
group.interface.new_socket(name="Power", in_out="INPUT", socket_type="NodeSocketFloat")
```

The `interface` API replaced `tree.inputs.new` in 4.0.

## Animation

`socket.driver_add("default_value", index)` with an expression such as `frame / 24 * 0.1`. Simple expressions using `frame` are evaluated even with Python auto-execution disabled, so the file animates for the recipient. Verified here by evaluating the depsgraph at frames 24 and 48. A driver on a material that no object uses is not evaluated (both read 0 in 5.3.1), so assign the material before checking values.

## Engines

Cycles and EEVEE share the node system but not every feature: `Shader to RGB` is EEVEE only, the OSL `Script` node needs Cycles. Test in the engine that will render. In 5.3.1 the EEVEE engine identifier is `BLENDER_EEVEE`.
