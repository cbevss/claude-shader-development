# Advanced: one look in two renderers, complete displacement, a Blender measurement

A bottle turned on a lathe profile with a gradient-mapped rim and a looping light band in HDR, tone mapped with AgX. `displacedShadow.mjs` displaces a lit sphere with matching normals and shadow, and exercises every `onBeforeCompile` anchor.

```bash
node scripts/render_three.mjs --project examples --scene examples/advanced/scene.mjs --size 360x480 --out out/hero
python examples/advanced/assemble.py out/hero --loop out/hero_loop.webp --sheet out/hero_views.png
node scripts/render_three.mjs --project examples --scene examples/advanced/shaderMaterialOnWebGPU.mjs --size 64x64 --out out/fail
blender -b -t 4 --python-exit-code 1 --python examples/advanced/blender_parity.py -- --out out/parity.json
node scripts/render_three.mjs --project examples --scene examples/advanced/displacedShadow.mjs --size 320x240 --out out/displaced
```

`assemble.py` needs pillow. Add `--param backend=webgpu --browser-arg=--enable-unsafe-webgpu` to the first command for the WebGPU backend.

Expected:

- `objectOnly.maxDifference` of 1: the ShaderMaterial and TSL versions match on the object.
- A background difference (2,3,8 against 0,0,1): `WebGLRenderer` does not tone map the clear colour, the node renderer tone maps the whole frame. Set the background after deciding which you want.
- The third command exits 1 with `Material "ShaderMaterial" is not compatible.` on purpose.
- `displacement_steps.png` shows missing normals, missing depth material and the complete version side by side; every value in `anchorMaxDifference` is above 0.
- `parity.json` shows the node rim within 0.0015 of `(1 - N.V)^3`. The result from this machine is committed as `blender_parity_result.json`.

Status: Tested. three 0.188.0, headless Chrome, Blender 5.3.1 Cycles CPU.
