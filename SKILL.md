---
name: shader-development
description: "Writes, wires and debugs shaders for Three.js (ShaderMaterial, onBeforeCompile, TSL) and Blender node trees from Python, with headless GLSL compile and render checks. Use for black or pink materials, compile errors, washed-out or too-dark colour, NaN sparkles, rim or gradient-map effects, scrolling UVs. Not for raymarching or multi-pass work (advanced-glsl-shaders) or PBR setup (photorealistic-materials)."
license: MIT
compatibility: "Guidance needs nothing. Scripts need Python 3.10+ with moderngl, numpy and pillow and an OpenGL 3.3 driver; Node.js with playwright-core and Chrome or Edge for the browser checks; three r188 and Blender 5.3 were the tested versions."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: technical
---

# Shader development

Write surface shaders that are correct before they are pretty: every vector in a known coordinate space, every colour in a known colour space, and every claim about the picture checked by compiling, rendering and reading pixels back. Never hand over a shader that has not been compiled in the environment that will run it.

## Settle first

Inspect the project before writing:

- Renderer: `WebGLRenderer` or `WebGPURenderer`? (`grep -rn "WebGPURenderer\|three/webgpu\|three/tsl"`.) This decides GLSL versus TSL; they are not interchangeable.
- Three.js version (`npm ls three`). Chunk names and TSL names change between releases.
- Output chain: `toneMapping`, `outputColorSpace`, any composer, `RenderPipeline` or custom render target.
- Blender version and engine (Cycles or EEVEE) if the look must exist there.

Ask only what changes the result: must it react to lights and shadows; must the same look ship in two renderers; which devices; is it rendered offline frame by frame.

## Choose the approach

| Need | Use | Avoid |
|---|---|---|
| Unlit or self-lit look on WebGLRenderer | `ShaderMaterial` | `RawShaderMaterial` unless you need to own every declaration |
| Keep PBR lighting, shadows, fog, add one term | `onBeforeCompile` with a cache key, or a node material slot | Re-implementing lighting in `ShaderMaterial` |
| WebGPURenderer, or new work that must run on both backends | TSL on a `*NodeMaterial` | `ShaderMaterial` and `onBeforeCompile` (not supported there) |
| Offline film render, or the client edits it | Blender node tree built by script | OSL Script node when EEVEE must show it |
| Prove the maths, test in CI | Standalone fragment shader + `scripts/glsl_harness.py` | Judging by eye in the full scene |

## Workflow

1. **State the contract.** List inputs (uniforms with units and ranges), the space of each vector, the colour space of each texture and colour, and what the output is (linear HDR, or display values). Exit: a written list; `templates/uniform_spec.json` is the shape.
2. **Get the maths right in isolation.** Put the term in a standalone fragment shader and render it with the harness; assert at least one pixel you can compute by hand (`scripts/colour_math.py` gives linear values). Exit: `--pixel` assertions pass and NaN count is 0.
3. **Wire it into the engine.** ShaderMaterial, TSL or nodes (see `references/threejs.md`, `references/tsl.md`, `references/blender-nodes.md`). Exit: it compiles with no console errors in the target renderer.
4. **Fix the output chain.** Exactly one tone map and one sRGB encode between your linear colour and the screen. Exit: an unlit plane of a known hex colour, with tone mapping off, reads back as that hex.
5. **Look at the false colours.** Normals, N·V, range (NaN, >1, <0). Exit: every odd colour is explained. `templates/debug_views.glsl`, `references/debugging-checklist.md`.
6. **Test motion.** Drive time from a uniform. Render first, middle, last and a large time value (3600 s). Exit: frame N is identical on a second run; no jitter or seam.
7. **Test hostile cases.** Grazing angles, back faces, non-uniform scale, orthographic camera, half and double pixel ratio, a phone if it ships there. Exit: `references/quality-control.md` checklist passes.

## Rules and reasons

- Compute lighting terms in **linear** light and encode once at the end, because adding or blending encoded values darkens mid-tones and shifts hues.
- In three.js `ShaderMaterial`, end the fragment shader with `#include <tonemapping_fragment>` then `#include <colorspace_fragment>`. Without them the material is darker than built-in ones and ignores `renderer.toneMapping`. They are inert while rendering into a render target, so keeping them is safe with post-processing.
- Set `texture.colorSpace = SRGBColorSpace` on colour images only. Normal, roughness, masks and lookup data stay unset, or the GPU "decodes" your data.
- `new Color('#hex')` is already linear inside three.js. Do not apply `pow(c, 2.2)` to it again.
- Renormalise interpolated vectors in the fragment stage. Halfway between two normals 90 degrees apart the length is 0.707.
- Keep both vectors of a dot product in the same space. `normalMatrix * normal` is view space; pair it with a view-space direction. `modelMatrix` is not a normal matrix under non-uniform scale.
- Guard `pow`, `sqrt`, `normalize`, `log` and division. `pow(x, y)` is undefined for `x < 0`; `clamp` or `max` the base. One NaN pixel spreads into a black blot through bloom or any blur.
- Never write `smoothstep(a, b, x)` with `a >= b`: undefined. Use `1.0 - smoothstep(b, a, x)`.
- Wrap time on the CPU (`(speed * t) % 1`) and pass the offset. 32-bit floats step by about 0.00024 at 3600, 16-bit floats by 2.
- Drive animation from your own uniform, not a built-in clock (TSL `time`, `performance.now`), so offline renders are repeatable.
- Every `onBeforeCompile` that varies its source needs `customProgramCacheKey`. The default key is the callback's text, so two materials with different closure values share one program.
- Anchor `onBeforeCompile` replacements and throw when the anchor is missing; an upgrade otherwise removes your effect silently.
- In Blender, address sockets by identifier (`A_Color`, `Factor_Float`), not name. Probe with `scripts/probe_blender_nodes.py` before targeting a new version.

## Failure, cause, fix

| Symptom | Likely cause | Fix |
|---|---|---|
| Mesh invisible, console shows shader error | Compile or link failure | Read the first error only; map its line (`scripts/webgl_check.mjs`) |
| Black with no error | NaN, zero-length normal, unset uniform (zero), missing lights | False-colour the range; check uniform names |
| Darker and more saturated than the design | No sRGB encode | Add `colorspace_fragment` |
| Pale, washed out | Encoded twice, or a colour texture left without `SRGBColorSpace` | Audit step 4 |
| Every instance drawn on top of the others, at the origin | `instanceMatrix` not applied in a ShaderMaterial, or a TSL `positionNode` built from `positionGeometry` | `references/threejs.md`, `references/tsl.md` |
| Looks right alone, wrong after adding a composer | Tone map or encode now happens in the wrong pass | One `OutputPass`, last (`RenderPipeline` does this itself on WebGPURenderer) |
| `Material "ShaderMaterial" is not compatible` | WebGPURenderer | Port to TSL |
| Second material looks like the first | Shared program | `customProgramCacheKey` |
| Rim follows the camera wrongly or swims | Mixed spaces | View-space normal with view-space V, or both in world space |
| Edge sparkles | Unclamped base in `pow`, or aliasing of a thin high-contrast term | Clamp; widen with `fwidth` |
| Fine on desktop, blocky on phone | `mediump` for UVs or time | `highp`, wrapped offsets |

More in `references/troubleshooting.md`.

## Acceptance criteria

- Compiles in the target renderer with zero errors and zero warnings you cannot explain.
- 0 NaN and 0 Inf pixels in the harness render; hand-computed pixels within 0.004 (1/255).
- A known flat colour reads back within 2/255 of the intended hex.
- Ported looks (GLSL and TSL) differ by at most 2/255 on the object.
- Re-rendering a given frame gives an identical image on the same machine.
- Loops: frame 0 equals frame N (`sample phase = i / N`, never `i / (N - 1)`).

## Scripts

```bash
python "${CLAUDE_SKILL_DIR}/scripts/glsl_harness.py" render shader.frag --out out.png --uniform uPower=3 --pixel 0.5,0.5=0,0,0
python "${CLAUDE_SKILL_DIR}/scripts/colour_math.py" hex 6fb7ff
node "${CLAUDE_SKILL_DIR}/scripts/webgl_check.mjs" --project . shader.vert shader.frag
node "${CLAUDE_SKILL_DIR}/scripts/render_three.mjs" --project . --scene scene.mjs --out frames
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/blender_nodes.py" -- --out rim.png
blender -b --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/probe_blender_nodes.py" -- --node ShaderNodeMix
```

- `glsl_harness.py`: compile and render a fragment shader on desktop GL; errors by file and line; NaN count; pixel assertions.
- `webgl_check.mjs`: compile standalone GLSL ES 3.00 in real WebGL 2, and link `name.vert` with `name.frag`. Stricter than desktop drivers. Not for `ShaderMaterial` source, which needs the declarations three.js adds: use `render_three.mjs`.
- `render_three.mjs`: run a three.js scene headlessly, save frames, fail on shader errors. The scene is a module exporting `async ({ width, height, params }) => ({ frames: [{ name, dataURL }], report })`; copy `examples/basic/scene.mjs`. `--project` must contain `three` and `playwright-core`; `--root` widens what the scene may import.
- `blender_nodes.py`: importable node builder (rim, gradient map, scrolling UV, node group, layout).

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | Stages, spaces, uniforms and varyings, precision, colour maths |
| `references/threejs.md` | Writing ShaderMaterial or patching a built-in material |
| `references/tsl.md` | WebGPURenderer, node materials, porting GLSL |
| `references/blender-nodes.md` | Building node trees from Python |
| `references/debugging-checklist.md` | Anything renders wrongly |
| `references/workflows.md` | Building a look, porting, upgrading three.js |
| `references/advanced-techniques.md` | Anti-aliasing, HDR output, parity, performance |
| `references/troubleshooting.md` | A specific error message or symptom |
| `references/quality-control.md` | Before delivery |
| `references/compatibility.md` | Versions and what was actually run |
| `references/sources.md` | Checking where a claim comes from |
| `examples/basic/` | Fresnel rim, GLSL and ShaderMaterial |
| `examples/intermediate/` | Gradient map, animated UV, TSL, instancing, patched standard material, fault views |
| `examples/advanced/` | One look in two renderers, loop render, displacement with correct normals and shadow, Blender parity |
| `templates/` | Debug views, rim presets, uniform spec |

## Related skills

- `advanced-glsl-shaders`: raymarching, SDFs, feedback and GPGPU.
- `procedural-texture-generation`: producing texture maps from noise.
- `photorealistic-materials`: standard PBR setup with Principled BSDF or MeshPhysicalMaterial.
- `holographic-effects`: hologram looks built on these basics.
- `procedural-vfx`: dissolves, trails, shockwaves and effect layering.

If a neighbour is not installed, say where the boundary is and carry on with the basics rather than stopping.
