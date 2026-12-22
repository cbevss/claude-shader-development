// The same effect in TSL (WebGPURenderer, or its WebGL 2 fallback backend).
import { MeshBasicNodeMaterial, Vector2 } from 'three/webgpu';
import { texture, uniform, uv, vec2, float, mix } from 'three/tsl';

export function createGradientMapNodeMaterial({ mask, ramp, speed = [0.11, 0.04], repeat = [2, 1] }) {
  const offset = uniform(new Vector2());
  const scaled = uv().mul(uniform(new Vector2(...repeat))).add(offset);
  const t = texture(mask, scaled).r;
  const lookup = vec2(mix(float(0.5 / 256), float(255.5 / 256), t), 0.5);

  const material = new MeshBasicNodeMaterial();
  material.name = 'GradientMapScrollTSL';
  material.colorNode = texture(ramp, lookup);
  material.userData.setScrollTime = (seconds) => {
    offset.value.set((speed[0] * seconds) % 1, (speed[1] * seconds) % 1);
  };
  return material;
}
