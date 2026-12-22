// Fresnel-style rim on an analytic sphere: no mesh needed, so the maths can be tested on its own.
#include "../shared/rim.glsl"

in vec2 v_uv;
out vec4 fragColor;

uniform vec3 uBase;       // linear
uniform vec3 uRim;        // linear
uniform float uPower;
uniform float uStrength;

void main() {
    vec2 p = (v_uv - 0.5) * 2.4;              // sphere radius 1 inside a 2.4 wide view
    float r2 = dot(p, p);
    float edge = max(fwidth(r2), 1e-5);       // one-pixel anti-aliased silhouette
    float inside = 1.0 - smoothstep(1.0 - edge, 1.0 + edge, r2);
    vec3 n = vec3(p, sqrt(max(1.0 - r2, 0.0))); // max() keeps sqrt away from negative inputs
    float nDotV = n.z;                        // orthographic view: V = (0, 0, 1)
    vec3 colour = uBase + uRim * uStrength * rimTerm(nDotV, uPower);
    fragColor = vec4(linearToSrgb(colour * inside), 1.0);
}
