// Rim term shared by the standalone examples. nDotV is dot(normal, towards the camera).
float rimTerm(float nDotV, float power) {
    return pow(1.0 - clamp(nDotV, 0.0, 1.0), power);
}

vec3 linearToSrgb(vec3 c) {
    c = clamp(c, 0.0, 1.0);
    return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}
