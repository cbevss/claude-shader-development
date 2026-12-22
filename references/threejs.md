# Three.js: ShaderMaterial and onBeforeCompile (r188, WebGLRenderer)

## What three.js adds to a ShaderMaterial

- `#version 300 es`, `highp` precision, `#define SHADER_TYPE/SHADER_NAME`, your `defines`.
- GLSL 1 spellings are mapped: `attribute`, `varying`, `texture2D`, `gl_FragColor`.
- Vertex: `modelMatrix`, `modelViewMatrix`, `projectionMatrix`, `viewMatrix`, `normalMatrix`, `cameraPosition`, `isOrthographic`, `position`, `normal`, `uv`.
- Fragment: `viewMatrix`, `cameraPosition`, `isOrthographic`, and the functions `toneMapping()` (when tone mapping is active) and `linearToOutputTexel()`.

It does not add output conversion. Do that yourself, last:

```glsl
gl_FragColor = vec4(linearColour, alpha);
#include <tonemapping_fragment>
#include <colorspace_fragment>
```

`toneMapping` is applied per material only when drawing to the canvas with `material.toneMapped === true`. Into a render target both chunks are identity, so the final pass must do both.

`RawShaderMaterial` adds only your defines: you declare version (via `glslVersion: GLSL3`), precision, uniforms and attributes. It gets no output conversion helpers you can rely on.

## Uniforms

```js
uniforms: { uTime: { value: 0 }, uTint: { value: new Color('#6fb7ff') }, uMap: { value: texture } }
material.uniforms.uTime.value = seconds;          // update the value, never replace the object each frame
```

`Color` converts hex and CSS strings from sRGB to linear. Textures decode according to `texture.colorSpace`. Keep per-object values either in separate materials (uniforms) or in attributes; changing `defines` or the source creates a new program and needs `needsUpdate = true`.

Identical source means a shared program: the four rim materials in `examples/basic` compile once.

## Instancing, skinning and morphs

A `ShaderMaterial` on an `InstancedMesh` gets `#define USE_INSTANCING` and `attribute mat4 instanceMatrix`, but nothing multiplies by it. Without the line below, every instance is drawn at the origin and no error is logged.

```glsl
vec4 local = vec4(position, 1.0);
vec3 n = normal;
#ifdef USE_INSTANCING
  local = instanceMatrix * local;
  mat3 im = mat3(instanceMatrix);                                             // inverse transpose for rotate + scale:
  n = im * (n / vec3(dot(im[0], im[0]), dot(im[1], im[1]), dot(im[2], im[2])));   // divide by scale squared, then rotate and scale
#endif
vNormalView = normalMatrix * n;
gl_Position = projectionMatrix * modelViewMatrix * local;
```

Per-instance values go in an `InstancedBufferAttribute` on the geometry (declare it as an `attribute`), not in one uniform per tile. Convert colours with `new Color(hex).toArray(array, offset)` so they arrive linear. `mesh.setColorAt` fills `instanceColor` and defines `USE_INSTANCING_COLOR` instead. Working case: `examples/intermediate/instancedTiles.mjs`.

Skinning and morph targets are the same story: include the `skinning_*` and `morph*` chunks yourself, or patch a built-in material, which already has them.

## Lights and fog in a ShaderMaterial

`lights: true` and `fog: true` require you to merge `UniformsLib` entries and include the matching chunks. If the surface must be lit, patch a built-in material instead.

## Patching a built-in material

```js
material.onBeforeCompile = (shader) => {
  Object.assign(shader.uniforms, uniforms);
  shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
    totalEmissiveRadiance += ...;`);
};
material.customProgramCacheKey = () => 'my-patch:v1';
```

The callback receives source with `#include` lines still unresolved, so anchor on them. `examples/advanced/displacedShadow.mjs` compiles a change at every anchor below and reports how much each one alters the picture; run it after an upgrade.

| Change | Anchor | Variable |
|---|---|---|
| Base colour, texture mixing | after `#include <color_fragment>` | `diffuseColor` (linear, `.a` is opacity) |
| Roughness or metalness from a mask | after `#include <roughnessmap_fragment>` / `<metalnessmap_fragment>` | `roughnessFactor`, `metalnessFactor` |
| Perturb the normal | after `#include <normal_fragment_maps>` | `normal` (view space) |
| Add light of your own | after `#include <emissivemap_fragment>` | `totalEmissiveRadiance` |
| Displace vertices | after `#include <begin_vertex>` | `transformed` (object space) |
| Final colour, still linear HDR | before `#include <opaque_fragment>` | `outgoingLight` |

`vViewPosition` in the standard material points from the fragment to the camera in view space. Code placed after `<colorspace_fragment>` works on encoded values; note that the built-in fog runs after it.

Displacement in `onBeforeCompile` does not reach the shadow pass: give the mesh a `customDepthMaterial` (and `customDistanceMaterial` for point lights) with the same position patch, and recompute normals if lighting must follow. `<beginnormal_vertex>` runs before `<begin_vertex>`, so set `objectNormal` there from the undisplaced `position`. See `references/advanced-techniques.md`.

Data stored on `material.userData` holds the uniform objects so the application can animate them before and after compilation.

## Errors

The renderer logs the program log plus both shader logs with a source excerpt. `renderer.debug.onShaderError` replaces that output; `renderer.debug.checkShaderErrors = false` removes the blocking checks in production, after you have tested. Reported line numbers refer to the assembled source (prefix plus resolved chunks), not your string.

## Upgrade hazards seen in the migration guide

- r185: `inverseTransformDirection()` deprecated; use `transformNormalByInverseViewMatrix()` or `transformDirectionByInverseViewMatrix()`.
- r180: `USE_LOGDEPTHBUF` became `USE_LOGARITHMIC_DEPTH_BUFFER`, `USE_REVERSEDEPTHBUF` became `USE_REVERSED_DEPTH_BUFFER`.
- r183: `Clock` deprecated in favour of `Timer`; `PostProcessing` renamed `RenderPipeline`.
- r188: `RE_IndirectSpecular()` lost its `irradiance` parameter and `iblIrradiance` is gone, which matters to patches of the lighting chunks. `AmbientLight` and `HemisphereLight` now add specular reflections and ambient occlusion is weaker, so a patched standard material can look different with no change to your code.

Read the guide for every release you skip.
