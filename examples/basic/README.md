# Basic: Fresnel-style rim

Demonstrates the rim term twice: on an analytic sphere in a standalone fragment shader (maths only, testable), and as a `ShaderMaterial` on real geometry with correct output conversion.

Run from the repository root:

```bash
python scripts/glsl_harness.py render examples/basic/rim_sphere.frag --size 480x480 --uniforms-file templates/uniform_spec.json --pixel 0.5,0.5=0.0431,0.0627,0.1255 --tolerance 0.001 --out out/rim_sphere.png
cd examples && npm install && cd ..
node scripts/render_three.mjs --project examples --scene examples/basic/scene.mjs --size 960x300 --out out/basic
```

Expected: the centre pixel equals the base colour `#0b1020`; `rim_presets.png` shows the four presets; the report says one program was compiled for four materials.

Status: Tested. Python 3.13, moderngl 5.13.0, three 0.188.0, headless Chrome.
