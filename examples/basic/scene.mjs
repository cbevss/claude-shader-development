// Renders the four rim presets from templates/rim_presets.json side by side.
import * as THREE from 'three';
import { createFresnelRimMaterial } from './fresnelRimMaterial.mjs';
import { RIM_PRESETS } from '../shared/presets.mjs';

export default async function ({ width, height }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(width, height, false);
  const camera = new THREE.PerspectiveCamera(30, width / height, 0.1, 100);
  camera.position.z = 6.6;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#000000');
  const geometry = new THREE.TorusKnotGeometry(0.62, 0.24, 200, 32);
  Object.values(RIM_PRESETS).forEach((preset, index) => {
    const mesh = new THREE.Mesh(geometry, createFresnelRimMaterial(preset));
    mesh.position.x = (index - 1.5) * 2.55;
    mesh.rotation.set(0.5, 0.4, 0);
    mesh.scale.setScalar(1.05);
    scene.add(mesh);
  });
  renderer.render(scene, camera);
  const gl = renderer.getContext();
  return {
    frames: [{ name: 'rim_presets', dataURL: renderer.domElement.toDataURL('image/png') }],
    report: { three: THREE.REVISION, glsl: gl.getParameter(gl.SHADING_LANGUAGE_VERSION), programs: renderer.info.programs.length },
  };
}
