// Vertex displacement on MeshStandardMaterial done completely: position, normal and shadow. Also checks
// that every onBeforeCompile anchor listed in references/threejs.md exists and compiles.
import * as THREE from 'three';
import { difference, pixelsOf } from '../shared/compare.mjs';

const HEIGHT_GLSL = /* glsl */`
uniform float uAmount, uFrequency, uPhase;
float rippleHeight(vec3 p) { return uAmount * sin(p.y * uFrequency + uPhase); }
vec3 displaced(vec3 p, vec3 n) { return p + n * rippleHeight(p); }
// Sphere centred on the origin: neighbours are found by stepping along the tangents and projecting
// back onto the sphere, where the undisplaced normal is known exactly.
vec3 displacedNormal(vec3 p, vec3 n) {
  vec3 helper = abs(n.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
  vec3 t = normalize(cross(helper, n));
  vec3 b = cross(n, t);
  float r = length(p), e = 0.01;
  vec3 nt = normalize(n + e * t), nb = normalize(n + e * b);
  vec3 centre = displaced(p, n);
  return normalize(cross(displaced(nt * r, nt) - centre, displaced(nb * r, nb) - centre));
}`;

function insert(source, anchor, code) {
  if (!source.includes(anchor)) throw new Error(`shader anchor not found: ${anchor}`);
  return source.replace(anchor, () => `${anchor}\n${code}`);   // a function, so "$" in GLSL text is safe
}

export function patchDisplacement(material, uniforms, { normals = true } = {}) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = insert(shader.vertexShader, '#include <common>', HEIGHT_GLSL);
    if (normals) {
      shader.vertexShader = insert(shader.vertexShader, '#include <beginnormal_vertex>', 'objectNormal = displacedNormal(position, normal);');
    }
    shader.vertexShader = insert(shader.vertexShader, '#include <begin_vertex>', 'transformed = displaced(position, normal);');
  };
  material.customProgramCacheKey = () => `ripple:${normals}`;
  return material;
}

const ANCHORS = [
  ['fragmentShader', '#include <color_fragment>', 'diffuseColor.rgb *= 0.9;'],
  ['fragmentShader', '#include <roughnessmap_fragment>', 'roughnessFactor *= 0.9;'],
  ['fragmentShader', '#include <metalnessmap_fragment>', 'metalnessFactor *= 0.9;'],
  ['fragmentShader', '#include <normal_fragment_maps>', 'normal = normalize(normal + vec3(0.1, 0.0, 0.0));'],
  ['fragmentShader', '#include <emissivemap_fragment>', 'totalEmissiveRadiance += vec3(0.05);'],
  ['vertexShader', '#include <begin_vertex>', 'transformed *= 1.05;'],
  ['fragmentShader', '#include <opaque_fragment>', 'outgoingLight *= 0.5;', 'before'],
];

async function sideBySide(urls, width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width * urls.length;
  canvas.height = height;
  const context = canvas.getContext('2d');
  for (const [index, url] of urls.entries()) {
    const image = new Image();
    image.src = url;
    await image.decode();
    context.drawImage(image, index * width, 0);
  }
  return canvas.toDataURL('image/png');
}

export default async function ({ width, height }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(width, height, false);
  renderer.shadowMap.enabled = true;
  const camera = new THREE.PerspectiveCamera(30, width / height, 0.1, 50);
  camera.position.set(0, 2.2, 8);
  camera.lookAt(0, 0.2, 0);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#10141c');
  const light = new THREE.DirectionalLight('#ffffff', 3);
  light.position.set(-2, 3, 2);
  light.castShadow = true;
  light.shadow.mapSize.set(1024, 1024);
  scene.add(light, new THREE.AmbientLight('#ffffff', 0.4));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.MeshStandardMaterial({ color: '#8a8f98', roughness: 0.9 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -1.3;
  floor.receiveShadow = true;
  scene.add(floor);

  const uniforms = { uAmount: { value: 0.16 }, uFrequency: { value: 9 }, uPhase: { value: 0 } };
  const plain = () => new THREE.MeshStandardMaterial({ color: '#c46a3c', roughness: 0.4 });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 192, 128), patchDisplacement(plain(), uniforms));
  mesh.castShadow = true;
  scene.add(mesh);
  mesh.geometry.computeBoundingSphere();
  mesh.geometry.boundingSphere.radius += uniforms.uAmount.value;   // frustum culling uses the undisplaced bounds

  const shoot = () => { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); };
  const withoutDepth = shoot();
  mesh.customDepthMaterial = patchDisplacement(new THREE.MeshDepthMaterial(), uniforms, { normals: false });
  const complete = shoot();
  mesh.material = patchDisplacement(plain(), uniforms, { normals: false });
  const withoutNormals = shoot();

  const [a, b, c] = await Promise.all([complete, withoutDepth, withoutNormals].map(pixelsOf));
  const base = plain();
  mesh.material = base;
  mesh.customDepthMaterial = undefined;
  const reference = await pixelsOf(shoot());
  const anchors = {};
  for (const [stage, anchor, code, where] of ANCHORS) {
    const material = plain();
    material.metalness = 0.5;
    material.onBeforeCompile = (shader) => {
      if (!shader[stage].includes(anchor)) throw new Error(`shader anchor not found: ${anchor}`);
      shader[stage] = shader[stage].replace(anchor, where === 'before' ? `${code}\n${anchor}` : `${anchor}\n${code}`);
    };
    material.customProgramCacheKey = () => anchor;
    mesh.material = material;
    anchors[anchor.slice(10, -1)] = (await difference(await pixelsOf(shoot()), reference)).maxDifference;
  }
  return {
    frames: [{ name: 'displacement_steps', dataURL: await sideBySide([withoutNormals, withoutDepth, complete], width, height) }],
    report: {
      three: THREE.REVISION,
      depthMaterialChanges: await difference(a, b),
      normalRecomputeChanges: await difference(a, c),
      anchorMaxDifference: anchors,
    },
  };
}
