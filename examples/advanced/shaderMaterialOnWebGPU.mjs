// Deliberate failure: WebGPURenderer cannot draw a GLSL ShaderMaterial. Running this scene shows the
// message to expect when a WebGL project is switched to the node renderer.
import * as THREE from 'three';
import { WebGPURenderer } from 'three/webgpu';

export default async function ({ width, height }) {
  const renderer = new WebGPURenderer({ forceWebGL: true });
  await renderer.init();
  renderer.setSize(width, height, false);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, width / height, 0.1, 10);
  camera.position.z = 3;
  scene.add(new THREE.Mesh(new THREE.BoxGeometry(), new THREE.ShaderMaterial()));
  renderer.render(scene, camera);
  return { frames: [], report: { three: THREE.REVISION } };
}
