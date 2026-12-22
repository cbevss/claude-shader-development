// False-colour views for finding a shader fault. Include, then replace the final colour with one of
// these. Each returns a display value: write it without tone mapping or sRGB encoding.

// Magenta = NaN, yellow = +Inf, cyan = -Inf, red = above 1, blue = negative, grey = normal range.
// Comparisons are used as well as isnan() because some drivers optimise isnan() loosely.
vec3 dbgRange(float x) {
    if (isnan(x) || !(x < 0.0 || x >= 0.0)) return vec3(1.0, 0.0, 1.0);
    if (isinf(x)) return x > 0.0 ? vec3(1.0, 1.0, 0.0) : vec3(0.0, 1.0, 1.0);
    if (x > 1.0) return vec3(1.0, 0.0, 0.0);
    if (x < 0.0) return vec3(0.0, 0.0, 1.0);
    return vec3(x);
}

// Signed values: negative blue, positive orange, black at zero, scaled by `range`.
vec3 dbgSigned(float x, float range) {
    float t = clamp(abs(x) / range, 0.0, 1.0);
    return x < 0.0 ? vec3(0.1, 0.4, 1.0) * t : vec3(1.0, 0.5, 0.05) * t;
}

// Unit vectors (normals, view directions): -1..1 mapped to 0..1. +X red, +Y green, +Z blue.
vec3 dbgVector(vec3 v) {
    return normalize(v) * 0.5 + 0.5;
}

// Length error of a vector that should be unit: black = within 1e-3, red = short, green = long.
vec3 dbgUnit(vec3 v) {
    float e = length(v) - 1.0;
    return abs(e) < 1e-3 ? vec3(0.0) : (e < 0.0 ? vec3(min(-e * 10.0, 1.0), 0.0, 0.0) : vec3(0.0, min(e * 10.0, 1.0), 0.0));
}

// UV inspection: red = u, green = v, checker every 0.1, blue outside 0..1.
vec3 dbgUV(vec2 uv) {
    float check = mod(floor(uv.x * 10.0) + floor(uv.y * 10.0), 2.0);
    float outside = float(any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0))));
    return vec3(fract(uv) * (0.75 + 0.25 * check), outside);
}

// Heat ramp for scalar 0..1 (loop counts, weights): black, blue, green, yellow, white.
vec3 dbgHeat(float t) {
    t = clamp(t, 0.0, 1.0) * 4.0;
    if (t < 1.0) return mix(vec3(0.0), vec3(0.0, 0.2, 1.0), t);
    if (t < 2.0) return mix(vec3(0.0, 0.2, 1.0), vec3(0.0, 0.8, 0.2), t - 1.0);
    if (t < 3.0) return mix(vec3(0.0, 0.8, 0.2), vec3(1.0, 0.9, 0.0), t - 2.0);
    return mix(vec3(1.0, 0.9, 0.0), vec3(1.0), t - 3.0);
}
