// Animated UV plus a three-stop gradient map, standalone. uTime is supplied by the caller so that
// frame N of an offline render is always the same image.
#include "../shared/rim.glsl"

in vec2 v_uv;
out vec4 fragColor;

uniform float uTime;        // seconds
uniform vec2 uSpeed;        // UV units per second
uniform vec3 uShadow;       // linear
uniform vec3 uMid;          // linear
uniform vec3 uHighlight;    // linear

float latticeValue(vec2 cell) {   // integer mixing: the same result on every GPU, unlike sin() hashes
    uint h = (uint(cell.x) * 73856093u) ^ (uint(cell.y) * 19349663u);
    h ^= h >> 13;
    h *= 1540483477u;
    h ^= h >> 15;
    return float(h & 16777215u) / 16777215.0;
}

float valueNoise(vec2 p, float period) {   // periodic, so scrolling wraps without a seam
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    float a = latticeValue(mod(i, period)), b = latticeValue(mod(i + vec2(1, 0), period));
    float c = latticeValue(mod(i + vec2(0, 1), period)), d = latticeValue(mod(i + vec2(1, 1), period));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

void main() {
    // Wrap the offset, not the coordinate: large uTime values otherwise cost float precision.
    vec2 uv = v_uv + fract(uSpeed * uTime);
    float n = 0.65 * valueNoise(uv * 6.0, 6.0) + 0.35 * valueNoise(uv * 12.0, 12.0);
    float t = smoothstep(0.2, 0.8, n);
    vec3 colour = t < 0.5 ? mix(uShadow, uMid, t * 2.0) : mix(uMid, uHighlight, t * 2.0 - 1.0);
    fragColor = vec4(linearToSrgb(colour), 1.0);
}
