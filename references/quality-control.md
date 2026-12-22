# Quality control

## Gate 1: correctness

- [ ] Compiles in every target renderer; zero console errors; every warning explained.
- [ ] Harness: 0 NaN, 0 Inf pixels.
- [ ] At least one hand-computed pixel within 1/255.
- [ ] Every uniform listed with unit, range and default; out-of-range values clamp safely.

## Gate 2: colour

- [ ] One tone map, one encode, in a named place.
- [ ] Known flat hex reads back within 2/255 (tone mapping off).
- [ ] Every texture's `colorSpace` (or Blender colour space) stated.
- [ ] Brand-critical colours measured in the final frame, not the source.

## Gate 3: picture

- [ ] Grazing angles, back faces, silhouette at 1x and 2x pixel ratio.
- [ ] No sparkles or crawling edges in a slow camera move (check consecutive frames).
- [ ] No banding in dark gradients at 8 bits.
- [ ] Orthographic and perspective cameras if both are used.
- [ ] Non-uniform scale.

## Gate 4: motion

- [ ] Time comes from the application; frame N reproducible.
- [ ] Loop: phase `i / N`; frame 0 and frame N identical.
- [ ] No jitter at t = 3600 s.

## Gate 5: delivery

- [ ] Frame time measured on the slowest target device, not the workstation.
- [ ] Compile hitch handled (`compileAsync`).
- [ ] Parameters in data, not edited source.
- [ ] Three.js or Blender version pinned and recorded.
