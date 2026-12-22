<p align="center">
  <img src="assets/banner.svg" alt="Shader Development: Write, wire and debug shaders for Three.js and Blender" width="100%">
</p>

# Shader Development

> With this skill installed, Claude Code writes surface shaders for Three.js and Blender, checks them by compiling and rendering headlessly, and debugs them with a fixed method.

[![Validate](https://github.com/cbevss/claude-shader-development/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-shader-development/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-shader-development?sort=semver)](https://github.com/cbevss/claude-shader-development/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

The skill covers the part of shader work where things usually go wrong: coordinate spaces, colour conversion, the difference between `ShaderMaterial` and TSL, program caching, undefined maths, and proving that a picture is what the code says. It ships tools as well as guidance: a desktop GLSL harness, a WebGL 2 compile checker, a headless three.js renderer and Blender node helpers.

![A looping light band over a gradient-mapped rim on a lathed bottle](assets/previews/hero_loop.webp)

Produced by `examples/advanced/scene.mjs` and `assemble.py`: three 0.188.0, WebGLRenderer with AgX, headless Chrome.

## What it does

- Writes `ShaderMaterial`, `onBeforeCompile` patches and TSL node materials with correct output conversion.
- Builds Blender shader node trees from Python using probed socket identifiers.
- Compiles and renders fragment shaders headlessly, reporting errors by file and line, NaN pixels and pixel assertions.
- Debugs with false-colour views and an ordered checklist.
- Handles the parts three.js leaves to you: instancing, displaced normals and shadows, program cache keys.
- Compares two implementations of a look numerically.

## Use cases

- A product film needs a rim and sweep look in a web hero and the same look in a Blender render.
- A material turned black, too dark or washed out after adding post-processing.
- A WebGL project is moving to `WebGPURenderer` and its GLSL materials must become TSL.
- A three.js upgrade broke a patched standard material.
- A CI job should fail when a shader stops compiling.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-shader-development --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-shader-development --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-shader-development.git ~/.claude/skills/shader-development
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-shader-development.git "$HOME\.claude\skills\shader-development"`. For a single project, clone into `.claude/skills/shader-development` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/shader-development`.

To update: `npx skills update shader-development --global`. To remove: `npx skills remove shader-development --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill from its description when a task is about shaders, or you can call it with `/shader-development ...`.

```text
Add a cool rim light to the bottle in scene.js without losing its shadows.
My ShaderMaterial is darker than the hex colour in the design. Find out why.
Convert these two ShaderMaterials to TSL and prove they look the same.
The screen shows black blobs spreading through the bloom. Debug the shader.
Write a gradient-map material with a scrolling mask that loops in 4 seconds.
Build the same rim look as a Blender node group driven from Python.
Add a shader compile check for src/shaders to CI.
```

## Example output

Four presets from `templates/rim_presets.json` on one `ShaderMaterial` program (`examples/basic/scene.mjs`, three 0.188.0):

![Torus knots with cool, warm, white and soft rim presets](assets/previews/rim_presets.png)

A rim added to `MeshStandardMaterial` in two modes; the left keeps the material's green emissive, the right replaces it (`examples/intermediate/scene.mjs`):

![Two lit torus knots with an added blue rim](assets/previews/patched_standard.png)

Vertex displacement on `MeshStandardMaterial`: normals not rebuilt, then shadow pass not patched, then complete (`examples/advanced/displacedShadow.mjs`, three 0.188.0):

![Three rippled spheres; the first is lit wrongly, the second casts a smooth shadow, the third is correct](assets/previews/displacement_steps.png)

Four faults shown raw (top) and in false colour (bottom): square root of a negative, division by zero, values above 1 and unnormalised normals (`examples/intermediate/debug_faults.frag` through `scripts/glsl_harness.py`, OpenGL 3.3, Radeon RX 9060 XT):

![Fault panels with magenta, yellow and red false colours](assets/previews/debug_false_colour.png)

The hero look's beauty, normal, N.V and range views (`examples/advanced`, headless Chrome):

![Four views of the bottle](assets/previews/hero_views.png)

The analytic sphere rim from the desktop harness, and the Blender node version with a gradient map (`scripts/glsl_harness.py`; `scripts/blender_nodes.py`, Blender 5.3.1 Cycles CPU, AgX):

<img src="assets/previews/rim_sphere.png" alt="Rim-lit sphere" width="240"> <img src="assets/previews/blender_rim.png" alt="Rim-lit torus rendered in Blender" width="320">

The scrolling gradient map from the desktop harness at t = 1.25 s (`examples/intermediate/gradient_scroll.frag`, downscaled to 384 px):

<img src="assets/previews/gradient_scroll.png" alt="Noise mapped through a three-stop gradient" width="240">

The harness on a broken shader:

```text
compile error:
bad.frag:4: 'oops' : undeclared identifier
    > fragColor = vec4(oops, 1.0);
bad.frag:4: '' : compilation terminated
    > fragColor = vec4(oops, 1.0);
```

Measured parity on 2026-12-22:

| Comparison | Maximum difference (8-bit) |
|---|---|
| Gradient map, ShaderMaterial against TSL (WebGL 2 and WebGPU) | 1 |
| Hero look on the object, AgX, ShaderMaterial against TSL | 1 |
| Instanced tiles, ShaderMaterial against TSL (WebGL 2 and WebGPU) | 0 |
| Hero look background, same scenes | 7 (clear colour is tone mapped only by the node renderer) |
| Blender node rim against the formula | 0.0015 of full scale |

## Compatibility

| Item | Status |
|---|---|
| three 0.188.0: ShaderMaterial, onBeforeCompile, TSL (WebGL 2 and WebGPU backends) | Tested |
| Blender 5.3.1 node helpers, Cycles | Tested |
| Desktop OpenGL 3.3 harness on Windows with AMD | Tested |
| Linux EGL or Mesa, NVIDIA, Apple, Edge | Documented, not tested |
| Blender 4.2 LTS to 5.0, mobile GPUs, Safari, Firefox | Conceptual |

Details in `references/compatibility.md`.

## Requirements

To use the guidance: Claude Code.

To run the scripts:

- Python 3.10 or newer (tested 3.13); `moderngl`, `numpy`, `pillow` for the harness, and an OpenGL 3.3 driver.
- Node.js (tested 26), `playwright-core` 1.66.1 and Google Chrome or Edge for the browser checks; `three` 0.188.0 for scenes. `cd examples && npm install` provides the packages.
- Blender 5.3 for the node scripts.

## Repository structure

```text
SKILL.md                 the working manual Claude reads
references/              fundamentals, three.js, TSL, Blender nodes, debugging, QC, sources
scripts/
  glsl_harness.py        compile and render a fragment shader, assert pixels
  glsl_source.py         include expansion and driver log parsing
  webgl_check.mjs        compile and link GLSL ES 3.00 in headless WebGL 2
  render_three.mjs       run a three.js scene headlessly and save frames
  browser_lib.mjs        shared browser and local server code
  blender_nodes.py       node builder helpers and demo render
  probe_blender_nodes.py dump node identifiers as JSON
  colour_math.py         sRGB, F0, Fresnel
  validate.py            repository checks
examples/                basic, intermediate, advanced, shared
templates/               debug views, rim presets, uniform spec
tests/                   pytest suite
assets/previews/         output of the examples
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests check the colour and Fresnel maths against known values, include and log mapping, harness error lines, rendered pixels, NaN detection, GLSL ES linking, GLSL against TSL parity, instancing, displacement, template consistency and every script's `--help`. Browser tests run after `npm install` in `examples/` with Chrome present; Blender tests run when `blender` is on PATH or `BLENDER_RUNNER` holds a command that starts it in background mode. Both skip otherwise, and harness tests skip when no OpenGL context can be created.

CI runs the validator and pytest on Ubuntu with no Blender and no Node packages, so the browser and Blender tests are skipped there.

Local result on 2026-12-22: 46 passed, 0 failed, 0 skipped, with Chrome and Blender present, on Windows 11, Python 3.13, three 0.188.0, Blender 5.3.1. Not tested: other operating systems and GPU vendors, EEVEE, mobile browsers.

## Troubleshooting

- Harness exit code 4: no OpenGL 3.3 context. Use a machine with a driver, install EGL and Mesa, or use `webgl_check.mjs`.
- `playwright-core is not installed`: pass `--project` pointing at the folder whose `node_modules` has it.
- A shader passes the harness and fails in the browser: desktop GLSL is more lenient. Run `webgl_check.mjs`.
- `Material "ShaderMaterial" is not compatible`: you are on `WebGPURenderer`; use TSL.
- Blender exits 0 after a Python error: add `--python-exit-code 1`.

More in `references/troubleshooting.md`.

## FAQ

**Does it work with React Three Fiber?** The material code does, since it is plain three.js; R3F wiring is not covered or tested.

**Why two GLSL checkers?** The desktop harness renders and measures without a browser. The WebGL checker applies the stricter GLSL ES rules your users' browsers apply.

**Can it check a whole three.js material?** Yes: write a small scene module and run `render_three.mjs`; shader errors make it exit 1.

**Will it write raymarchers?** That belongs to `advanced-glsl-shaders`.

## Known limitations

- Surface and screen-space fragment work only; no compute, geometry or tessellation stages.
- The harness draws one fullscreen triangle; textures load as raw 8-bit data with linear filtering and no mipmaps.
- `webgl_check.mjs` checks standalone GLSL ES only; `ShaderMaterial` source has to go through `render_three.mjs`.
- `render_three.mjs` serves plain modules without a bundler, so scenes cannot import TypeScript or `.glsl?raw` files.
- Mesa and NVIDIA log parsing has been checked against sample strings only.
- Rendered values can differ by a code value between GPUs.

## Related skills

- [advanced-glsl-shaders](https://github.com/cbevss/claude-advanced-glsl-shaders): raymarching, SDFs, multi-pass and GPGPU.
- [procedural-texture-generation](https://github.com/cbevss/claude-procedural-texture-generation): texture maps from code.
- [photorealistic-materials](https://github.com/cbevss/claude-photorealistic-materials): standard PBR materials.
- [holographic-effects](https://github.com/cbevss/claude-holographic-effects): hologram looks.
- [procedural-vfx](https://github.com/cbevss/claude-procedural-vfx): effect techniques and layering.

The collection hub is [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections with a primary source and tested examples are welcome; see `CONTRIBUTING.md`.

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE)
