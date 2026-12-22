// ShaderMaterial (WebGL) and TSL (WebGPURenderer) gradient-map panels plus the patched standard material.
import * as THREE from 'three';
import * as WEBGPU from 'three/webgpu';
import { bandTexture, gradientRamp } from './gradientRamp.mjs';
import { createGradientMapMaterial, setScrollTime } from './gradientMapMaterial.mjs';
import { createGradientMapNodeMaterial } from './gradientMapNodes.mjs';
import { patchStandardRim } from './patchStandardRim.mjs';
import { difference, pixelsOf } from '../shared/compare.mjs';

const STOPS = ['#0a0f2a', '#1f6f8b', '#ffd9a0'];
const TIME = 2.5;

export default async function ({ width, height, params }) {
  const mask = bandTexture();
  const ramp = gradientRamp(STOPS);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new THREE.PlaneGeometry(2, 2);

  const webgl = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
  webgl.setSize(width, height, false);
  const glslMaterial = createGradientMapMaterial({ mask, ramp });
  setScrollTime(glslMaterial, TIME);
  webgl.render(new THREE.Mesh(quad, glslMaterial), camera);
  const glslURL = webgl.domElement.toDataURL('image/png');

  const node = new WEBGPU.WebGPURenderer({ forceWebGL: params.backend !== 'webgpu' });
  await node.init();
  node.setSize(width, height, false);
  const nodeMaterial = createGradientMapNodeMaterial({ mask, ramp });
  nodeMaterial.userData.setScrollTime(TIME);
  node.render(new THREE.Mesh(quad, nodeMaterial), camera);
  const tslURL = node.domElement.toDataURL('image/png');

  // Patched built-in: the two modes must give different pictures, which proves the cache key works.
  webgl.setSize(width, height, false);
  const view = new THREE.PerspectiveCamera(30, width / height, 0.1, 100);
  view.position.z = 7.4;
  const scene = new THREE.Scene();
  const light = new THREE.DirectionalLight('#ffffff', 2.5);
  light.position.set(-2, 3, 2);
  scene.add(light);
  const geometry = new THREE.TorusKnotGeometry(0.55, 0.2, 200, 32);
  ['add', 'replace'].forEach((mode, index) => {
    const material = patchStandardRim(new THREE.MeshStandardMaterial({ color: '#7a2f20', emissive: '#001a08', roughness: 0.35 }), { mode });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.x = index ? 0.95 : -0.95;
    mesh.rotation.set(0.5, 0.4, 0);
    scene.add(mesh);
  });
  webgl.render(scene, view);
  const patchedURL = webgl.domElement.toDataURL('image/png');

  return {
    frames: [
      { name: 'gradient_shadermaterial', dataURL: glslURL },
      { name: 'gradient_tsl', dataURL: tslURL },
      { name: 'patched_standard', dataURL: patchedURL },
    ],
    report: {
      three: THREE.REVISION,
      nodeBackend: node.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2 fallback',
      shaderMaterialVersusTsl: await difference(await pixelsOf(glslURL), await pixelsOf(tslURL)),
      patchedPrograms: webgl.info.programs.filter((p) => p.cacheKey.includes('standard-rim')).map((p) => p.cacheKey.match(/standard-rim:\w+/)[0]).sort(),
    },
  };
}
