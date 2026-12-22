# Compatibility

Run on Windows 11, AMD Radeon RX 9060 XT (driver 26.12.1), on 2026-12-22.

| Item | Status | Version or note |
|---|---|---|
| `glsl_harness.py`, desktop OpenGL | Tested | moderngl 5.13.0, OpenGL 3.3, Python 3.13 |
| `glsl_harness.py` on Linux EGL or Mesa | Documented, not tested | falls back to the `egl` backend |
| Mesa and NVIDIA log formats in the parser | Documented, not tested | parsed from sample strings in tests, not from those drivers |
| `webgl_check.mjs` | Tested | headless Chrome, WebGL GLSL ES 3.00, playwright-core 1.66.1, Node 26 |
| Microsoft Edge channel | Documented, not tested | `--channel msedge` |
| ShaderMaterial and `onBeforeCompile` examples | Tested | three 0.188.0, WebGLRenderer; includes instancing, displaced shadow and every anchor in the table |
| `lights: true` or `fog: true` in a ShaderMaterial, `customDistanceMaterial`, skinned meshes | Documented, not tested | |
| TSL examples, WebGL 2 backend | Tested | three 0.188.0 |
| TSL examples, WebGPU backend | Tested | headless Chrome with `--param backend=webgpu` (and `--browser-arg=--enable-unsafe-webgpu` for the advanced scene) |
| ShaderMaterial rejected by WebGPURenderer | Tested | three 0.188.0 |
| Other three.js releases | Documented, not tested | read the migration guide |
| Blender node helpers, probe, rim measurement | Tested | Blender 5.3.1, Cycles CPU |
| EEVEE rendering of these trees | Documented, not tested | |
| Blender 4.2 LTS to 5.0 | Conceptual | `new_material` sets `use_nodes` when no tree exists; socket identifiers must be probed |
| Mobile GPUs, Safari, Firefox | Conceptual | precision and driver behaviour not exercised |
| OSL | Documented, not tested | mentioned only for engine choice |
