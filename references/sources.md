# Sources

| Source | URL | Version or date of the source | Used for | Checked |
|---|---|---|---|---|
| three.js ShaderMaterial docs | https://raw.githubusercontent.com/mrdoob/three.js/r188/docs/pages/ShaderMaterial.html.md | r188 | properties, WebGLRenderer only | 2026-12-22 |
| three.js WebGLProgram source | https://raw.githubusercontent.com/mrdoob/three.js/r188/src/renderers/webgl/WebGLProgram.js | r188 | injected prefix, output functions | 2026-12-22 |
| three.js Material source | https://github.com/mrdoob/three.js/blob/r188/src/materials/Material.js | r188 | onBeforeCompile, customProgramCacheKey | 2026-12-22 |
| three.js Migration Guide | https://github.com/mrdoob/three.js/wiki/Migration-Guide | entries r178 to r189 | renames and removals | 2026-12-22 |
| Three.js Shading Language wiki | https://github.com/mrdoob/three.js/wiki/Three.js-Shading-Language | read 2026-12-22 | TSL names | 2026-12-22 |
| three.js manual, colour management | https://threejs.org/manual/pages/color-management.html | read 2026-12-22 | working space, texture colour spaces | 2026-12-22 |
| MDN WebGL best practices | https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices | read 2026-12-22 | precision table, compile checks | 2026-12-22 |
| Khronos ES 3.0 reference, pow | https://registry.khronos.org/OpenGL-Refpages/es3.0/html/pow.xhtml | ES 3.0 | undefined inputs | 2026-12-22 |
| Khronos ES 3.0 reference, smoothstep | https://registry.khronos.org/OpenGL-Refpages/es3.0/html/smoothstep.xhtml | ES 3.0 | edge order | 2026-12-22 |
| ModernGL reference | https://moderngl.readthedocs.io/en/5.12.0/reference/moderngl.html | 5.12.0 | standalone context | 2026-12-22 |
| Blender manual source, Layer Weight | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/shader_nodes/input/layer_weight.rst | main | Blend, outputs | 2026-12-22 |
| Blender manual source, Fresnel | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/shader_nodes/input/fresnel.rst | main | IOR behaviour | 2026-12-22 |
| Blender manual source, Geometry | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/shader_nodes/input/geometry.rst | main | Incoming, Normal | 2026-12-22 |
| Blender manual source, Drivers | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/animation/drivers/drivers_panel.rst | main | simple expressions | 2026-12-22 |
| Blender manual source, colour spaces | https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/color_management/color_spaces.rst | main | Non-Color, scene linear | 2026-12-22 |

Also read from the installed `three@0.188.0` package: the colour-space, tone-mapping and standard-material shader chunks, `WebGLOutput.js`, `WebGLRenderer.js`, `WebGLShadowMap.js`, the instancing and depth-material chunks, `NodeMaterial.js` and the TSL accessor nodes. Blender identifiers come from probing 5.3.1. Where this skill states a measured value, the script that measured it is in `examples/`.
