// Scrolling mask remapped through a gradient texture: ShaderMaterial (WebGLRenderer).
import { ShaderMaterial, Vector2 } from 'three';

export function createGradientMapMaterial({ mask, ramp, speed = [0.11, 0.04], repeat = [2, 1] }) {
  return new ShaderMaterial({
    name: 'GradientMapScroll',
    uniforms: {
      uMask: { value: mask },
      uRamp: { value: ramp },
      uOffset: { value: new Vector2() },
      uRepeat: { value: new Vector2(...repeat) },
      uSpeed: { value: new Vector2(...speed) },
    },
    vertexShader: /* glsl */`
      uniform vec2 uRepeat;
      uniform vec2 uOffset;
      varying vec2 vUv;
      void main() {
        vUv = uv * uRepeat + uOffset;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMask;
      uniform sampler2D uRamp;
      varying vec2 vUv;
      void main() {
        float t = texture2D(uMask, vUv).r;
        // Sample between the first and last texel centres of the 256-wide ramp.
        vec3 colour = texture2D(uRamp, vec2(mix(0.5 / 256.0, 255.5 / 256.0, t), 0.5)).rgb;
        gl_FragColor = vec4(colour, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

// Call once per frame with the shot time in seconds. The offset is wrapped on the CPU.
export function setScrollTime(material, seconds) {
  const { uOffset, uSpeed } = material.uniforms;
  uOffset.value.set((uSpeed.value.x * seconds) % 1, (uSpeed.value.y * seconds) % 1);
}
