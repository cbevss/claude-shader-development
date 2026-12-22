# Debugging checklist

Work from the top. Change one thing at a time and keep the last working version.

## 1. Does it compile and link?

- [ ] Read the console. Fix the **first** error only; later ones are often its echo.
- [ ] Map the line: `webgl_check.mjs` or `glsl_harness.py` report your file and line.
- [ ] Compiles on desktop but not the web? GLSL ES: no implicit int-to-float in many places drivers forgive, precision required, loop and indexing limits.
- [ ] Link errors: a fragment input with no matching vertex output (name and type). Give `webgl_check.mjs` both `name.vert` and `name.frag`.

## 2. Is anything drawn?

Replace the output with `vec4(1.0, 0.0, 1.0, 1.0)`.

- [ ] Still nothing: the problem is not the fragment shader. Check `gl_Position`, camera near/far, frustum culling of displaced meshes (`mesh.frustumCulled = false` to test), face culling, depth state.
- [ ] Magenta appears: continue.

## 3. Are the inputs what you think?

| Output this | Expect | If not |
|---|---|---|
| `dbgUV(vUv)` | red rightwards, green upwards, no blue | missing or flipped UVs |
| `dbgVector(n)` | smooth gradient; facing camera is light blue | wrong space, flat or missing normals |
| `dbgUnit(n)` before normalising | near black | normals shortened by interpolation or scaled |
| `vec3(dot(n, v))` | white centre, dark edges | V has the wrong sign or space |
| `vec3(uValue)` | the value you set | misspelt uniform (the harness lists unused names) |
| the raw texture sample | the image | wrong sampler, wrap or colour space |

## 4. Is the range sane?

`dbgRange(x)` on each suspect scalar: magenta NaN, yellow +Inf, cyan -Inf, red above 1, blue below 0.

![Four faults, raw above and false colour below](../assets/previews/debug_false_colour.png)

Do not manufacture a NaN with `z / z` to test this: the desktop compiler used here folded it to 1. Use `sqrt` of a negative uniform expression.

Raw, a NaN here shows black and infinity shows white: indistinguishable from intended values.

## 5. Is it the colour chain?

- [ ] Draw a flat known hex with tone mapping off; read the pixel. Darker means no encode; lighter means two.
- [ ] Disable post-processing. Re-enable one pass at a time.
- [ ] List each texture and its `colorSpace`.

## 6. Is it time or precision?

- [ ] Freeze time. Then set it to 3600.
- [ ] On the failing device, force `highp` and compare.

## 7. Bisect

Return early with each intermediate value in turn (`gl_FragColor = vec4(vec3(x), 1.0); return;`) until the first wrong one. Write it through the same output path every time, or deliberately bypass tone mapping and encoding for false colours.

## 8. Capture

For state problems (blend, depth, wrong texture bound) use a frame capture tool such as Spector.js or RenderDoc; reading the shader will not find them.

## Using the helpers

`templates/debug_views.glsl` works with the harness and `webgl_check.mjs` through `#include "..."`. In a three.js string material, paste the functions into the source.
