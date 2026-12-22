# Workflows

## A. Build a stylised surface look

1. Collect a reference frame; name its layers (body colour, rim, sweep, pattern). One term per layer.
2. Pick colours as sRGB hex in one parameter object. Convert once at the boundary.
3. Prototype each term alone in the harness. Assert one pixel.
4. Compose by addition for light-like layers, `mix` for paint-like layers, multiplication for masks.
5. Move into the engine. Add tone mapping and encode.
6. Tune with tone mapping **on**: AgX and ACES compress and desaturate highlights, so a band colour chosen as hex will not appear as that hex. If brand colour must be exact, render that element in a pass without tone mapping (`material.toneMapped = false` on a canvas render).
7. Deliver parameters, not edited source (`templates/rim_presets.json`).

Decision: if the surface must receive shadows or environment reflections, switch at step 5 to patching a standard or node material.

## B. Port ShaderMaterial to TSL

1. Inventory: uniforms, varyings, built-ins, chunks, defines.
2. Render reference frames from the GLSL version at fixed uniform values.
3. Port; fill `colorNode` on a basic node material.
4. Same geometry, camera, tone mapping and antialiasing; compare pixels (`examples/shared/compare.mjs`).
5. Run on both backends if both ship.

Exit: at most 2/255 difference on the object; background differences explained.

## C. Upgrade three.js under custom shaders

1. Read the migration guide for every intermediate release.
2. Run the scenes through `render_three.mjs` before upgrading and keep the frames.
3. Upgrade, run again, compare. A thrown "anchor not found" is the good outcome.

## D. Take a web look into Blender

1. Copy the parameters, not the code.
2. Rebuild with `blender_nodes` helpers; use explicit maths where values must match.
3. Choose the view transform deliberately. AgX in Blender and AgX in three.js are separate implementations; match by eye on a grey ramp or compare in `Standard` against `NoToneMapping`.
4. Verify with a measurement render (`examples/advanced/blender_parity.py` is the pattern).

## E. Offline frame render of a real-time effect

1. Replace every clock with `frame / fps`.
2. Seed all randomness; hash from coordinates, not `Math.random` per frame.
3. Render at 2x and downscale if the term aliases.
4. For a loop, `phase = i / N`, and animate only by whole periods.
