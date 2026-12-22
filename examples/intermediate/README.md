# Intermediate: gradient map, animated UV, patched standard material, fault views

- `gradient_scroll.frag`: periodic noise scrolled by a wrapped offset and mapped through three stops.
- `gradientMapMaterial.mjs` and `gradientMapNodes.mjs`: one effect in ShaderMaterial and TSL, compared pixel by pixel.
- `patchStandardRim.mjs`: a rim added to `MeshStandardMaterial`, with a program cache key.
- `instancedTiles.mjs`: per-instance colour and a looping sweep on an `InstancedMesh`, in ShaderMaterial and TSL.
- `debug_faults.frag`: four faults, raw and in false colour.

```bash
python scripts/glsl_harness.py render examples/intermediate/gradient_scroll.frag --uniform uTime=1.25 --uniform uSpeed=0.1,0.04 --uniform uShadow=0.003,0.005,0.03 --uniform uMid=0.014,0.16,0.26 --uniform uHighlight=1,0.69,0.35 --out out/gradient.png
python scripts/glsl_harness.py render examples/intermediate/debug_faults.frag --uniform uZero=0 --size 960x400 --allow-nan --out out/faults.png
node scripts/render_three.mjs --project examples --scene examples/intermediate/scene.mjs --size 640x480 --out out/intermediate
node scripts/render_three.mjs --project examples --scene examples/intermediate/instancedTiles.mjs --size 480x320 --out out/tiles
```

Add `--param backend=webgpu` to either of the last two commands to use the WebGPU backend.

Expected: `shaderMaterialVersusTsl.maxDifference` of 1 or less, and two distinct programs `standard-rim:add` and `standard-rim:replace`. For the tiles: `firstTile.got` equals `#6fb7ff`, `loopDifference` 0, both versions identical, and `coverage.positionGeometry` near 0.03 against 0.68, which shows the instance transform being lost. `--allow-nan` is needed because the fault shader produces NaN on purpose.

Status: Tested. three 0.188.0 (both backends), moderngl 5.13.0, headless Chrome.
