// A wall of instanced tiles with a per-instance colour and a looping sweep, in ShaderMaterial and TSL.
// ShaderMaterial does not apply instanceMatrix for you; leaving it out draws every tile at the origin.
import * as THREE from 'three';
import * as WEBGPU from 'three/webgpu';
import { positionGeometry, positionLocal, uniform, vec3, instancedBufferAttribute, smoothstep, abs } from 'three/tsl';
import { difference, pixelsOf } from '../shared/compare.mjs';

const TINTS = ['#6fb7ff', '#ffb067', '#8fd6a8'];
const GRID = [6, 4];
const SWEEP = 0.8;           // linear light added at the centre of the sweep
const WIDTH = 0.12;          // half width in wall units (the wall is 0..1)

const vertexShader = /* glsl */`
attribute vec3 aTint;
attribute float aPhase;
varying vec3 vTint;
varying float vPhase;
void main() {
  vTint = aTint;
  vPhase = aPhase;
  vec4 local = vec4(position, 1.0);
  #ifdef USE_INSTANCING      // defined by three.js when the object is an InstancedMesh
    local = instanceMatrix * local;
  #endif
  gl_Position = projectionMatrix * modelViewMatrix * local;
}`;

const fragmentShader = /* glsl */`
uniform float uPhase;
varying vec3 vTint;
varying float vPhase;
void main() {
  float d = abs(vPhase - uPhase);
  float sweep = 1.0 - smoothstep(0.0, ${WIDTH.toFixed(3)}, d);
  gl_FragColor = vec4(vTint + ${SWEEP.toFixed(3)} * sweep, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Both ends lie outside the wall, so phase 0 and phase 1 are the same picture.
export const sweepCentre = (phase) => -WIDTH + (1 + 2 * WIDTH) * (((phase % 1) + 1) % 1);

function tiles(material) {
  const count = GRID[0] * GRID[1];
  const geometry = new THREE.PlaneGeometry(0.28, 0.4);
  const tints = new Float32Array(count * 3);
  const phases = new Float32Array(count);
  const mesh = new THREE.InstancedMesh(geometry, material, count);
  const matrix = new THREE.Matrix4();
  for (let i = 0; i < count; i++) {
    const x = i % GRID[0];
    const y = Math.floor(i / GRID[0]);
    matrix.makeTranslation((x + 0.5) / GRID[0] * 2 - 1, (y + 0.5) / GRID[1] * 2 - 1, 0);
    mesh.setMatrixAt(i, matrix);
    new THREE.Color(TINTS[i % TINTS.length]).toArray(tints, i * 3);   // linear, like a colour uniform
    phases[i] = (x + 0.5) / GRID[0];
  }
  geometry.setAttribute('aTint', new THREE.InstancedBufferAttribute(tints, 3));
  geometry.setAttribute('aPhase', new THREE.InstancedBufferAttribute(phases, 1));
  return mesh;
}

export default async function ({ width, height, params }) {
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -1, 1);
  const webgl = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  webgl.setSize(width, height, false);
  const uPhase = { value: 0 };
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#000000');
  scene.add(tiles(new THREE.ShaderMaterial({ name: 'Tiles', uniforms: { uPhase }, vertexShader, fragmentShader })));
  const shoot = (phase) => {
    uPhase.value = sweepCentre(phase);
    webgl.render(scene, camera);
    return webgl.domElement.toDataURL('image/png');
  };
  const [start, middle, end] = [shoot(0), shoot(0.5), shoot(1)];

  const node = new WEBGPU.WebGPURenderer({ antialias: false, forceWebGL: params.backend !== 'webgpu' });
  await node.init();
  node.setSize(width, height, false);
  const phase = uniform(sweepCentre(0.5));
  const nodeTiles = tiles(null);
  const tint = instancedBufferAttribute(nodeTiles.geometry.getAttribute('aTint'));
  const column = instancedBufferAttribute(nodeTiles.geometry.getAttribute('aPhase'));
  const build = (positionNode) => {
    const material = new WEBGPU.MeshBasicNodeMaterial();
    const sweep = smoothstep(0, WIDTH, abs(column.sub(phase))).oneMinus();
    material.colorNode = tint.add(sweep.mul(SWEEP));
    if (positionNode) material.positionNode = positionNode;
    return material;
  };
  const nodeScene = new THREE.Scene();
  nodeScene.background = new THREE.Color('#000000');
  nodeScene.add(nodeTiles);
  const shootNode = (positionNode) => {
    nodeTiles.material = build(positionNode);
    node.render(nodeScene, camera);
    return node.domElement.toDataURL('image/png');
  };
  const tsl = shootNode(null);
  const fromLocal = shootNode(positionLocal.add(vec3(0, 0, 0)));
  const fromGeometry = shootNode(positionGeometry.add(vec3(0, 0, 0)));   // discards the instance transform

  const read = async (url, u, v) => {
    const data = await pixelsOf(url);
    const at = (Math.floor((1 - v) * height) * width + Math.floor(u * width)) * 4;
    return `#${[...data.slice(at, at + 3)].map((c) => c.toString(16).padStart(2, '0')).join('')}`;
  };
  const lit = async (url) => {
    const data = await pixelsOf(url);
    let count = 0;
    for (let i = 0; i < data.length; i += 4) if (data[i] + data[i + 1] + data[i + 2] > 0) count++;
    return Number((count / (width * height)).toFixed(3));
  };
  return {
    frames: [{ name: 'tiles_start', dataURL: start }, { name: 'tiles_middle', dataURL: middle }, { name: 'tiles_tsl', dataURL: tsl }],
    report: {
      three: THREE.REVISION,
      nodeBackend: node.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2 fallback',
      firstTile: { expected: TINTS[0], got: await read(start, 0.5 / GRID[0], 0.5 / GRID[1]) },
      loopDifference: (await difference(await pixelsOf(start), await pixelsOf(end))).maxDifference,
      shaderMaterialVersusTsl: await difference(await pixelsOf(middle), await pixelsOf(tsl)),
      coverage: { shaderMaterial: await lit(middle), positionLocal: await lit(fromLocal), positionGeometry: await lit(fromGeometry) },
    },
  };
}
