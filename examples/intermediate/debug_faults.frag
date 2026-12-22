// Four common faults, each shown raw (top half) and through a false-colour view (bottom half).
#include "../../templates/debug_views.glsl"

in vec2 v_uv;
out vec4 fragColor;
uniform float uZero;   // 0.0: stands in for data the compiler cannot fold away

void main() {
    float column = floor(v_uv.x * 4.0);
    vec2 local = vec2(fract(v_uv.x * 4.0), fract(v_uv.y * 2.0));
    bool raw = v_uv.y >= 0.5;
    float x = local.x;
    vec3 colour;

    if (column == 0.0) {                 // sqrt of a negative number
        float value = sqrt(x - 0.5 + uZero);
        colour = raw ? vec3(value) : dbgRange(value);
    } else if (column == 1.0) {          // division by zero on one line of pixels and beyond
        float value = x / max(local.y - 0.5, uZero);
        colour = raw ? vec3(value) : dbgRange(value);
    } else if (column == 2.0) {          // HDR values clipping unnoticed
        float value = 2.0 * x;
        colour = raw ? vec3(value) : dbgRange(value);
    } else {                             // interpolated normals that were not renormalised
        vec3 n = mix(vec3(-0.7071, 0.0, 0.7071), vec3(0.7071, 0.0, 0.7071), x);
        colour = raw ? n * 0.5 + 0.5 : dbgUnit(n);
    }
    if (abs(local.y - 0.5) > 0.49 || local.x < 0.02) colour = vec3(0.2);
    fragColor = vec4(colour, 1.0);
}
