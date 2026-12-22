# Fundamentals

## The two stages

| Stage | Runs | Must write | Typical work |
|---|---|---|---|
| Vertex | once per vertex | `gl_Position` (clip space) | transforms, displacement, per-vertex data for interpolation |
| Fragment | once per covered sample | colour output | shading, texture lookups, masks |

- Uniform: constant across a draw call, set by the application. An unset numeric uniform reads as zero.
- Attribute: per-vertex input (`position`, `normal`, `uv`).
- Varying: written by the vertex stage, interpolated perspective-correctly across the triangle. Interpolation is linear: anything non-linear (length, normalisation, `pow`) computed per vertex is wrong between vertices.

Put work in the vertex stage when it is linear or the mesh is dense; keep it in the fragment stage when the mesh is coarse or the function curves.

## Coordinate spaces

| Space | How to get there | Use for |
|---|---|---|
| Object | `position` | patterns that stick to the model |
| World | `modelMatrix * vec4(position, 1)` | effects that sweep through a set, world-aligned gradients |
| View | `modelViewMatrix * vec4(position, 1)` | N·V terms: the camera is at the origin |
| Clip | `projectionMatrix * view` | `gl_Position` only |
| NDC | clip.xyz / clip.w | -1 to 1; screen effects |
| Screen | `gl_FragCoord.xy` | pixels, origin bottom left, centres at .5 |
| UV | attribute | textures; origin bottom left in three.js geometry |

Normals do not transform like positions. Under non-uniform scale use the inverse transpose of the upper 3x3, which three.js supplies as `normalMatrix` (object to view). Test: scale a sphere (1, 3, 1) and compare the dbgVector view with expectation.

The direction towards the camera in view space is `normalize(-mvPosition.xyz)` for a perspective camera and `(0, 0, 1)` for an orthographic one.

## Precision

| Qualifier | Representation (WebGL 2) | Relative precision |
|---|---|---|
| `highp float` | IEEE 32-bit | 2^-24 |
| `mediump float` | at least 16-bit float | 2^-10 |
| `lowp float` | 10-bit fixed | 2^-8 absolute |

- The fragment stage has no default float precision in GLSL ES: declare `precision highp float;`. three.js inserts it for `ShaderMaterial`.
- Desktop drivers usually run `mediump` as 32-bit, so precision bugs appear only on mobile.
- Spacing of consecutive floats near x is about `2^(floor(log2 x) - 23)` for 32-bit and `- 10` for 16-bit. At x = 3600: 0.00024 and 2.0.
- Large world coordinates: subtract a local origin on the CPU.

## Colour

Light adds linearly. Screens and 8-bit images store sRGB-encoded values.

```
decode: c <= 0.04045  ? c / 12.92 : ((c + 0.055) / 1.055) ^ 2.4
encode: c <= 0.0031308 ? c * 12.92 : 1.055 * c^(1/2.4) - 0.055
luminance of LINEAR Rec.709: 0.2126 R + 0.7152 G + 0.0722 B
```

Encoded 0.5 is linear 0.214. A shader that writes its linear 0.214 without encoding shows 0.214 where 0.5 was meant.

Order at the end of a frame: scene-linear HDR, exposure, tone map, encode. Blending, fog, bloom and antialiasing resolve are physically right only before the encode.

## Fresnel and rim

Reflectance at normal incidence from air: `F0 = ((n - 1) / (n + 1))^2`, 0.04 for n = 1.5, 0.020 for water (1.33).

Schlick: `F = F0 + (1 - F0)(1 - cos θ)^5`. For n = 1.5 it stays within 0.04 of the exact unpolarised Fresnel over the whole range.

The "rim light" used in motion design is not Fresnel. It is `(1 - N·V)^p` with p chosen for taste (1.5 soft wrap, 3 edge light, 5 and above a hairline). Call it a rim, and use Schlick only when you mean reflectance. On flat faces N·V barely varies, so a rim does nothing useful on a box: bevel the edges or use a different cue.

## UV animation

`uv + speed * t` with `RepeatWrapping`. The pattern must tile. For a loop of length T, `speed * T` must be a whole number of tiles on each axis. Avoid `fract(uv)` on a mipmapped texture: the jump in the coordinate makes the implicit derivatives huge at the wrap and draws a line; let the sampler wrap, or use `textureGrad` with the derivatives of the unwrapped coordinate.
