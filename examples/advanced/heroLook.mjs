// A commercial-style surface look written twice from one parameter set: gradient-mapped rim over a
// dark body with a looping light band. All maths is in linear light; tone mapping happens last.
import { Color, ShaderMaterial } from 'three';
import { MeshBasicNodeMaterial, Color as NodeColor } from 'three/webgpu';
import {
  uniform, float, vec3, mix, smoothstep, fract, abs, normalView, positionViewDirection, positionGeometry,
} from 'three/tsl';

export const LOOK = {
  body: '#070a12',
  rimInner: '#1f4f9a',
  rimOuter: '#d8f0ff',
  band: '#ffc58a',
  rimPower: 2.4,
  rimStrength: 1.8,
  bandStrength: 2.2,
  bandWidth: 0.16,       // half width in object units
  bandTravel: [-2.0, 2.0],
  bandTilt: 0.35,        // height gained per unit of x
};

export const DEBUG_VIEWS = { beauty: 0, normal: 1, nDotV: 2, range: 3 };

const vertexShader = /* glsl */`
varying vec3 vNormalView;
varying vec3 vViewPosition;
varying vec3 vObject;

void main() {
  vObject = position;
  vNormalView = normalMatrix * normal;
  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  vViewPosition = -mvPosition.xyz;
  gl_Position = projectionMatrix * mvPosition;
}`;

const fragmentShader = /* glsl */`
uniform vec3 uBody, uRimInner, uRimOuter, uBand;
uniform float uRimPower, uRimStrength, uBandStrength, uBandWidth, uBandTilt, uBandCentre;
uniform int uDebug;
varying vec3 vNormalView;
varying vec3 vViewPosition;
varying vec3 vObject;

void main() {
  vec3 n = normalize(vNormalView) * (gl_FrontFacing ? 1.0 : -1.0);
  vec3 v = isOrthographic ? vec3(0.0, 0.0, 1.0) : normalize(vViewPosition);
  float nDotV = clamp(dot(n, v), 0.0, 1.0);
  float rim = pow(1.0 - nDotV, uRimPower);

  vec3 rimColour = mix(uRimInner, uRimOuter, smoothstep(0.25, 0.85, rim));   // gradient map of the rim
  float d = abs(vObject.y - uBandTilt * vObject.x - uBandCentre);
  float band = 1.0 - smoothstep(0.0, uBandWidth, d);

  vec3 colour = uBody + rimColour * rim * uRimStrength + uBand * band * uBandStrength * (0.15 + 0.85 * rim);

  if (uDebug != 0) {   // false colour bypasses tone mapping and sRGB encoding on purpose
    if (uDebug == 1) gl_FragColor = vec4(n * 0.5 + 0.5, 1.0);
    else if (uDebug == 2) gl_FragColor = vec4(vec3(nDotV), 1.0);
    else {
      float peak = max(colour.r, max(colour.g, colour.b));
      gl_FragColor = vec4(peak > 1.0 ? vec3(1.0, 0.0, 0.0) : vec3(peak), 1.0);   // red = HDR value
    }
    return;
  }
  gl_FragColor = vec4(colour, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export function bandCentre(phase, look = LOOK) {
  const [from, to] = look.bandTravel;
  return from + (to - from) * (((phase % 1) + 1) % 1);   // both ends are off the object, so it loops
}

export function createHeroShaderMaterial(look = LOOK) {
  const colour = (hex) => ({ value: new Color(hex) });
  return new ShaderMaterial({
    name: 'HeroLook',
    uniforms: {
      uBody: colour(look.body), uRimInner: colour(look.rimInner), uRimOuter: colour(look.rimOuter), uBand: colour(look.band),
      uRimPower: { value: look.rimPower }, uRimStrength: { value: look.rimStrength },
      uBandStrength: { value: look.bandStrength }, uBandWidth: { value: look.bandWidth },
      uBandTilt: { value: look.bandTilt }, uBandCentre: { value: bandCentre(0.5, look) }, uDebug: { value: 0 },
    },
    vertexShader,
    fragmentShader,
  });
}

export function createHeroNodeMaterial(look = LOOK) {
  const colour = (hex) => uniform(new NodeColor(hex));
  const centre = uniform(bandCentre(0.5, look));

  const rim = float(1).sub(normalView.dot(positionViewDirection).clamp(0, 1)).pow(look.rimPower);
  const rimColour = mix(colour(look.rimInner), colour(look.rimOuter), smoothstep(0.25, 0.85, rim));
  const d = abs(positionGeometry.y.sub(positionGeometry.x.mul(look.bandTilt)).sub(centre));
  const band = smoothstep(0.0, look.bandWidth, d).oneMinus();

  const material = new MeshBasicNodeMaterial();
  material.name = 'HeroLookTSL';
  material.colorNode = vec3(colour(look.body))
    .add(rimColour.mul(rim).mul(look.rimStrength))
    .add(colour(look.band).mul(band).mul(look.bandStrength).mul(rim.mul(0.85).add(0.15)));
  material.userData.setPhase = (phase) => { centre.value = bandCentre(phase, look); };
  return material;
}
