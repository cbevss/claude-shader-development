// Add a rim to the built-in MeshStandardMaterial and keep its lighting, maps, shadows and fog.
import { Color } from 'three';

function replaceOnce(source, anchor, replacement) {
  // Fail loudly: after a three.js upgrade a missing anchor would otherwise do nothing, silently.
  if (!source.includes(anchor)) throw new Error(`shader anchor not found: ${anchor}`);
  return source.replace(anchor, replacement);
}

export function patchStandardRim(material, { rim = '#6fb7ff', power = 3, strength = 1.4, mode = 'add' } = {}) {
  const uniforms = {
    uRim: { value: new Color(rim) },
    uRimPower: { value: power },
    uRimStrength: { value: strength },
  };
  material.userData.rim = uniforms;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    const operator = mode === 'replace' ? '=' : '+=';     // changes the SOURCE, so it needs a cache key
    shader.fragmentShader = replaceOnce(
      shader.fragmentShader,
      '#include <common>',
      '#include <common>\nuniform vec3 uRim;\nuniform float uRimPower;\nuniform float uRimStrength;',
    );
    shader.fragmentShader = replaceOnce(
      shader.fragmentShader,
      '#include <emissivemap_fragment>',
      `#include <emissivemap_fragment>
       totalEmissiveRadiance ${operator} uRim * uRimStrength
         * pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), uRimPower);`,
    );
  };
  // Without this, programs are keyed on onBeforeCompile.toString(), which is identical for every
  // mode, and the second material silently reuses the first material's program.
  material.customProgramCacheKey = () => `standard-rim:${mode}`;
  return material;
}
