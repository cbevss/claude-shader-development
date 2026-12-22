// Fresnel rim as a three.js ShaderMaterial (WebGLRenderer only).
import { Color, ShaderMaterial } from 'three';

const vertexShader = /* glsl */`
varying vec3 vNormalView;
varying vec3 vViewPosition;   // from the fragment towards the camera, view space

void main() {
  vNormalView = normalMatrix * normal;
  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  vViewPosition = -mvPosition.xyz;
  gl_Position = projectionMatrix * mvPosition;
}`;

const fragmentShader = /* glsl */`
uniform vec3 uBase;
uniform vec3 uRim;
uniform float uPower;
uniform float uStrength;
varying vec3 vNormalView;
varying vec3 vViewPosition;

void main() {
  // Interpolated unit vectors are shorter than 1, so normalise here, not only in the vertex stage.
  vec3 n = normalize(vNormalView) * (gl_FrontFacing ? 1.0 : -1.0);
  vec3 v = isOrthographic ? vec3(0.0, 0.0, 1.0) : normalize(vViewPosition);
  float rim = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), uPower);
  gl_FragColor = vec4(uBase + uRim * uStrength * rim, 1.0);   // linear working space
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export function createFresnelRimMaterial({ base = '#0b1020', rim = '#6fb7ff', power = 3, strength = 1.4 } = {}) {
  return new ShaderMaterial({
    name: 'FresnelRim',
    uniforms: {
      uBase: { value: new Color(base) },   // Color() converts sRGB hex to linear
      uRim: { value: new Color(rim) },
      uPower: { value: power },
      uStrength: { value: strength },
    },
    vertexShader,
    fragmentShader,
  });
}
