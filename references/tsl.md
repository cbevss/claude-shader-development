# TSL node materials (r188)

TSL builds a node graph in JavaScript that three.js compiles to WGSL (WebGPU) or GLSL (WebGL 2 fallback). Use it with `WebGPURenderer`; that renderer rejects `ShaderMaterial` with `Material "ShaderMaterial" is not compatible`.

```js
import { WebGPURenderer, MeshBasicNodeMaterial } from 'three/webgpu';
import { uniform, uv, texture, normalView, positionViewDirection, float } from 'three/tsl';
const renderer = new WebGPURenderer();        // { forceWebGL: true } selects the WebGL 2 backend
await renderer.init();                        // required before synchronous render calls
```

Check `renderer.backend.isWebGPUBackend` and report which one ran.

## Vocabulary

| GLSL | TSL |
|---|---|
| `uniform float u;` | `const u = uniform(1.0)`; set `u.value` |
| `a * b + c` | `a.mul(b).add(c)` |
| `1.0 - x` | `x.oneMinus()` |
| `clamp(x,0,1)` | `x.clamp(0, 1)` or `saturate(x)` |
| `mix`, `smoothstep`, `pow`, `fract` | same names, or methods |
| `texture(map, uv)` | `texture(map, uvNode)` |
| view normal, to-camera | `normalView`, `positionViewDirection` (handles orthographic) |
| object position | `positionGeometry` (before skinning and morphing), `positionLocal` (after) |
| functions | `Fn(([a, b]) => { ... })` |
| `if`, `for` | `If(cond, () => {}).Else(...)`, `Loop(n, ({ i }) => {})` inside `Fn` |
| mutable local | `.toVar()` then `.assign()`, `.addAssign()` |
| varying | `varying(node)` or `vertexStage(node)` |

Plain JavaScript `if` runs once at build time: use it to choose a variant, `If` for per-pixel decisions.

## Material slots

`colorNode` (base colour), `emissiveNode`, `roughnessNode`, `metalnessNode`, `normalNode`, `positionNode` (vertex, object space), `opacityNode`, `outputNode` (replaces the final output). Prefer filling a slot on `MeshStandardNodeMaterial` to writing lighting. This is the replacement for `onBeforeCompile`.

### `positionNode` runs last

In r188 morphing, skinning, batching and instancing write to `positionLocal` first; `positionNode` then replaces the result. So:

- Offset from `positionLocal`: `positionLocal.add(offset)` keeps the instance and bone transforms. The offset is applied after them, in mesh space. Instancing was measured; the order for skinning and morphs is read from `NodeMaterial.setupPosition`.
- A node built from `positionGeometry` discards them. Measured on 24 tiles in `examples/intermediate/instancedTiles.mjs`: 68% of the frame covered from `positionLocal`, 2.8% (one tile) from `positionGeometry`.

This changed in r185; the migration guide has the note. Per-instance data: `instancedBufferAttribute(new InstancedBufferAttribute(array, itemSize))`.

## Colour and time

- `new Color('#hex')` in `uniform()` is linear, as in WebGL.
- The renderer tone maps and encodes the whole frame in an output step, including a `Color` background. `WebGLRenderer` rendering straight to the canvas tone maps materials only, not the clear colour. Measured with AgX in `examples/advanced`: background (2,3,8) against (0,0,1), object pixels within 1/255.
- `time` is elapsed renderer time. For deterministic frames use your own `uniform()`.

## Porting GLSL to TSL

1. Port the maths line by line, one named constant per GLSL local.
2. Compare renders with the same camera, geometry, tone mapping and antialiasing setting; require 2/255 or better on the object.
3. If they differ, output intermediate terms in both and compare those. Usual causes: `normalView` already flips on back faces, so do not flip it twice; `positionGeometry` versus `positionLocal`; clear colour and tone mapping.
4. From r187 TSL widens mixed operand types to a common type, so code written for an older release can compile differently: write `float()`, `int()` and `vec3()` explicitly at the joins.

`glslFn` and `wgslFn` embed native source, but tie the material to that backend language; avoid them where portability is the point.
