# Advanced techniques

## Analytic anti-aliasing for hard edges

Multisampling smooths geometry edges, not edges computed inside a triangle. Widen the step by the pixel footprint:

```glsl
float w = max(fwidth(d), 1e-6);            // change of d across one pixel; 0 would make smoothstep undefined
float mask = smoothstep(-w, w, d);
```

`fwidth` of a value that has already been through `fract` or `floor` spikes at the jump: take the derivative of the continuous value. Derivatives exist only in the fragment stage.

Thin bright rims on dense curvature alias because `(1-N.V)^8` changes faster than a pixel. Lower the exponent, or fade intensity as `fwidth(rim)` approaches 1.

## Design in HDR, decide the clip

A band at 2.2 and a rim at 1.8 are deliberate HDR so tone mapping rolls them off and bloom can threshold them. The range view (`examples/advanced`, `uDebug = 3`) shows which pixels exceed 1. Keep an HDR (half float) target until the final pass; 8-bit linear targets band badly in the shadows.

## Gradient maps

Index a 256x1 ramp by a scalar (luminance, rim, age). Sample between texel centres: `u = 0.5/256 + t * 255/256`. Author stops in sRGB; blend in linear (or blend in the space the designer previewed, and say which). Store as an sRGB texture for shadow precision.

## Parity across renderers

Treat the look as a specification with test values. Compare numerically: object pixels, then background, then edges. Differences on edges only are antialiasing; differences over the whole object are colour chain or space errors.

## Variants and cost

- `defines` create separate programs: good for removing whole branches, bad in hundreds.
- A uniform branch is cheap; a divergent branch over texture samples is not.
- Compile before the cut: `renderer.compileAsync(scene, camera)` avoids a hitch on first appearance.
- Measure before optimising. Fill cost scales with covered pixels and overdraw: halve the resolution; if frame time barely changes, the fragment shader is not the bottleneck.

## Displacement done properly

Four parts; leaving one out is the usual fault.

1. **Position**: after `<begin_vertex>`, `transformed = displaced(position, normal);`
2. **Normal**: after `<beginnormal_vertex>`, rebuild `objectNormal` from two neighbouring displaced points:

   ```glsl
   vec3 t = normalize(cross(helper, n)), b = cross(n, t);          // helper: any axis not parallel to n
   vec3 c = displaced(p, n);
   objectNormal = normalize(cross(displaced(pt, nt) - c, displaced(pb, nb) - c));   // pt = p stepped along t
   ```

   The neighbour must lie on the undisplaced surface with that surface's normal. That is exact for a plane or sphere; on an arbitrary mesh `p + e * t` with the same normal is an approximation that ignores curvature. Step about the vertex spacing: much smaller loses float precision, much larger blurs detail.
3. **Shadow**: `mesh.customDepthMaterial = patch(new MeshDepthMaterial())` with the position change only.
4. **Bounds**: add the maximum displacement to `geometry.boundingSphere.radius`, or culling removes the mesh near the frame edge.

![No normals, then no depth material, then complete](../assets/previews/displacement_steps.png)

`examples/advanced/displacedShadow.mjs`, left to right: normals not rebuilt (highlights ignore the ridges), depth material missing (the shadow is still a plain sphere), complete.
