// Turntable-free hero loop: a lathed bottle, the look in GLSL and TSL, false-colour views and a
// measured parity check between the two renderers.
import * as THREE from 'three';
import * as WEBGPU from 'three/webgpu';
import { createHeroShaderMaterial, createHeroNodeMaterial, bandCentre, DEBUG_VIEWS } from './heroLook.mjs';
import { difference, pixelsOf } from '../shared/compare.mjs';

function bottle() {
  // Corners are rounded by hand: a spline through sharp corners overshoots and leaves creases that
  // the rim term shows immediately.
  const profile = [
    [0, -1.6], [0.66, -1.6], [0.7, -1.585], [0.72, -1.54], [0.72, -1.0], [0.72, -0.4], [0.72, 0.2],
    [0.72, 0.45], [0.705, 0.58], [0.66, 0.69], [0.57, 0.8], [0.42, 0.92], [0.32, 0.99], [0.27, 1.07],
    [0.25, 1.18], [0.25, 1.34], [0.27, 1.37], [0.3, 1.39], [0.3, 1.61], [0.28, 1.65], [0.24, 1.66], [0, 1.66],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  return new THREE.LatheGeometry(profile, 160);
}

function setup(width, height) {
  const camera = new THREE.PerspectiveCamera(24, width / height, 0.1, 100);
  camera.position.set(0, 0.9, 9.2);
  camera.lookAt(0, 0, 0);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#020308');
  return { camera, scene };
}

export default async function ({ width, height, params }) {
  const frameCount = Number(params.frames ?? 36);
  const geometry = bottle();
  const frames = [];

  const webgl = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  webgl.setSize(width, height, false);
  webgl.toneMapping = THREE.AgXToneMapping;
  const glsl = setup(width, height);
  const material = createHeroShaderMaterial();
  glsl.scene.add(new THREE.Mesh(geometry, material));
  const shoot = () => { webgl.render(glsl.scene, glsl.camera); return webgl.domElement.toDataURL('image/png'); };

  // The loop is antialiased; the parity renders are not, so that edges can be compared exactly.
  const smooth = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  smooth.setSize(width, height, false);
  smooth.toneMapping = THREE.AgXToneMapping;
  for (let i = 0; i < frameCount; i++) {
    material.uniforms.uBandCentre.value = bandCentre(i / frameCount);
    smooth.render(glsl.scene, glsl.camera);
    frames.push({ name: `frame_${String(i).padStart(3, '0')}`, dataURL: smooth.domElement.toDataURL('image/png') });
  }
  material.uniforms.uBandCentre.value = bandCentre(0.5);
  const reference = shoot();
  for (const [name, value] of Object.entries(DEBUG_VIEWS)) {
    material.uniforms.uDebug.value = value;
    frames.push({ name: `view_${name}`, dataURL: shoot() });
  }

  const node = new WEBGPU.WebGPURenderer({ antialias: false, forceWebGL: params.backend !== 'webgpu' });
  await node.init();
  node.setSize(width, height, false);
  node.toneMapping = THREE.AgXToneMapping;
  const tsl = setup(width, height);
  const nodeMaterial = createHeroNodeMaterial();
  nodeMaterial.userData.setPhase(0.5);
  tsl.scene.add(new THREE.Mesh(geometry, nodeMaterial));
  node.render(tsl.scene, tsl.camera);
  const tslURL = node.domElement.toDataURL('image/png');
  frames.push({ name: 'parity_tsl', dataURL: tslURL }, { name: 'parity_glsl', dataURL: reference });

  const a = await pixelsOf(reference);
  const b = await pixelsOf(tslURL);
  return {
    frames,
    report: {
      three: THREE.REVISION,
      nodeBackend: node.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2 fallback',
      toneMapping: 'AgX',
      shaderMaterialVersusTsl: await difference(a, b),
      objectOnly: await difference(a, b, { skipBackground: true }),
      backgroundPixel: { shaderMaterial: [...a.slice(0, 3)], tsl: [...b.slice(0, 3)] },
    },
  };
}
