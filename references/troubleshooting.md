# Troubleshooting

| Symptom or message | Cause | Fix |
|---|---|---|
| `'x' : undeclared identifier` | typo, or a built-in that `RawShaderMaterial` does not declare | declare it, or use `ShaderMaterial` |
| `'constructor' : not enough data provided` | usually follows another error | fix the first one |
| `No precision specified for (float)` | raw ES shader without precision | `precision highp float;` |
| `'=' : dimension mismatch` | assigning float to vec3 | `vec3(x)` |
| `THREE.NodeBuilder: Material "ShaderMaterial" is not compatible.` | WebGPURenderer | port to TSL |
| `shader anchor not found` (from the patch example) | chunk renamed in your three.js version | find the new anchor in `ShaderLib` |
| Uniform change has no effect | replaced the `uniforms` entry after compile, or patched material without keeping the uniform object | mutate `.value` |
| Source change has no effect | cached program | `needsUpdate = true`, and a cache key that reflects the change |
| All instances overlap at the origin, no error | `instanceMatrix` not applied | `references/threejs.md`, Instancing |
| Skinned or instanced mesh collapses after setting `positionNode` | node starts from `positionGeometry` | start from `positionLocal` |
| Shadow keeps the old shape | depth pass uses the undisplaced mesh | `customDepthMaterial` with the same patch |
| Texture black | not loaded, or `DataTexture` without `needsUpdate` | set it |
| Non-power-of-two or data texture smears | wrap or filter defaults | set `wrapS`, `wrapT`, filters explicitly |
| Effect vanishes at screen edge | displaced mesh culled by original bounds | enlarge bounds |
| Transparent object occludes others | depth write on | `depthWrite = false`, sort |
| Harness exit 4 | no OpenGL 3.3 context (headless server) | install EGL and Mesa, or use `webgl_check.mjs` |
| Harness warns a uniform is unused | misspelt, or optimised away because it does not affect output | check spelling |
| `playwright-core is not installed` | wrong `--project` | point it at the folder with `node_modules` |
| `webgl_check` reports `position` or `gl_FragColor` undeclared | source written for `ShaderMaterial` | run it through `render_three.mjs` |
| `scene did not finish within 120 s` | a promise in the scene never settles | fix it, or raise `--timeout` |
| Browser fails to launch | Chrome absent | `--channel msedge` |
| Blender `KeyError: no socket` | name used instead of identifier, or version change | probe the node |
| Blender colours paler or flatter than hex | AgX view transform | `Standard`, or accept it in the grade |
| Blender script "succeeds" after a traceback | missing `--python-exit-code 1` | add it |
