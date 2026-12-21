import * as THREE from "three";
import type { Daylight } from "./daylight";

interface ModelData {
  solid: number[];
  glass: number[];
}

const SKY_LIGHTS = 8;
const PANE_VALUES = 18;
const LIT_GROUPS = 4;
const LIT_SHARE = 0.2;
const DARK_GLASS = new THREE.Color("#2b333e");
const LAMP = new THREE.Color("#ffc680");

function geometry(values: ArrayLike<number>) {
  const result = new THREE.BufferGeometry();
  result.setAttribute("position", new THREE.BufferAttribute(new Float32Array(values), 3));
  result.computeVertexNormals();
  return result;
}

function shadowLight(radius: number, mapSize: number, softness: number) {
  const light = new THREE.DirectionalLight();
  light.castShadow = true;
  light.shadow.mapSize.set(mapSize, mapSize);
  light.shadow.bias = -0.001;
  light.shadow.normalBias = (radius * 4) / mapSize;
  light.shadow.radius = softness;
  const { camera } = light.shadow;
  camera.left = camera.bottom = -radius;
  camera.right = camera.top = radius;
  camera.near = radius * 0.5;
  camera.far = radius * 4;
  return light;
}

function createGround(radius: number) {
  const material = new THREE.MeshLambertMaterial({ color: 0x4a4a4d, transparent: true, depthWrite: false });
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec2 vGround;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvGround = position.xy;");
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec2 vGround;")
      .replace("#include <opaque_fragment>", `#include <opaque_fragment>
        float reach = 1.0 - smoothstep(0.35, 1.0, length(vGround) / ${(radius * 2).toFixed(2)});
        gl_FragColor.a = reach * reach;`);
  };
  const ground = new THREE.Mesh(new THREE.CircleGeometry(radius * 2, 96), material);
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  return ground;
}

const fraction = (value: number) => value - Math.floor(value);

// Splits panes into dark ones and groups that light up in the evening.
// The pane nearest to `home` that the viewer can see stays lit until the end.
function sortPanes(glass: number[], solid: THREE.Mesh, home?: { near: THREE.Vector3; viewer: THREE.Vector3 }) {
  const dark: number[] = [];
  const groups: number[][] = Array.from({ length: LIT_GROUPS }, () => []);
  let last: number[] = [];
  const panes = Array.from({ length: glass.length / PANE_VALUES }, (_, index) =>
    glass.slice(index * PANE_VALUES, (index + 1) * PANE_VALUES));
  if (home) {
    const middle = (pane: number[]) => new THREE.Vector3(
      (pane[0] + pane[6]) / 2, (pane[1] + pane[7]) / 2, (pane[2] + pane[8]) / 2);
    const nearest = panes
      .map((pane) => ({ pane, centre: middle(pane) }))
      .sort((a, b) => a.centre.distanceTo(home.near) - b.centre.distanceTo(home.near));
    const ray = new THREE.Raycaster();
    last = nearest.slice(0, 80).find(({ centre }) => {
      ray.set(centre.clone().addScaledVector(home.viewer, 0.6), home.viewer);
      return ray.intersectObject(solid).length === 0;
    })?.pane ?? [];
  }
  panes.forEach((pane, index) => {
    if (pane === last) return;
    const chance = fraction(Math.sin((index + 1) * 12.9898) * 43758.5453);
    if (home && chance < LIT_SHARE) groups[Math.floor((chance / LIT_SHARE) * LIT_GROUPS)].push(...pane);
    else dark.push(...pane);
  });
  return { dark, groups, last };
}

export function createSchoolScene(data: ModelData, home?: { near: THREE.Vector3; viewer: THREE.Vector3 }) {
  const scene = new THREE.Scene();
  const solid = new THREE.Mesh(geometry(data.solid), new THREE.MeshLambertMaterial({
    color: 0xf4f1ea, side: THREE.DoubleSide,
  }));
  const bounds = new THREE.Box3().setFromObject(solid);
  const size = bounds.getSize(new THREE.Vector3());
  const radius = size.length() / 2;

  const panes = sortPanes(data.glass, solid, home);
  const glass = new THREE.Mesh(geometry(panes.dark), new THREE.MeshLambertMaterial({
    color: DARK_GLASS, side: THREE.DoubleSide,
  }));
  const lamps = [...panes.groups, panes.last].filter((values) => values.length).map((values) =>
    new THREE.Mesh(geometry(values), new THREE.MeshLambertMaterial({
      color: DARK_GLASS, emissive: LAMP, emissiveIntensity: 0, side: THREE.DoubleSide,
    })));
  for (const mesh of [solid, glass, ...lamps]) mesh.castShadow = mesh.receiveShadow = true;
  const ground = createGround(radius);

  const sun = shadowLight(radius * 1.1, 2048, 2);
  const ambient = new THREE.AmbientLight();
  const dome = Array.from({ length: SKY_LIGHTS }, (_, index) => {
    const height = 0.3 + (0.62 * (index + 0.5)) / SKY_LIGHTS;
    const angle = index * 2.39996;
    const flat = Math.sqrt(1 - height * height);
    const light = shadowLight(radius * 1.1, 512, 4);
    light.position.set(Math.cos(angle) * flat, height, Math.sin(angle) * flat).setLength(radius * 2.2);
    light.shadow.autoUpdate = false;
    light.shadow.needsUpdate = true;
    return light;
  });
  scene.add(solid, glass, ...lamps, ground, sun, ambient, ...dome);

  return {
    scene,
    size,
    light(day: Daylight, time: number) {
      sun.position.copy(day.direction).setLength(radius * 2.2);
      sun.color.copy(day.sun);
      sun.intensity = day.sunPower;
      ambient.color.copy(day.sky);
      ambient.intensity = day.skyPower * 0.6;
      dome.forEach((light) => {
        light.color.copy(day.sky);
        light.intensity = day.skyPower * 0.3;
      });
      lamps.forEach((lamp, index) => {
        const on = THREE.MathUtils.smoothstep(time, 2.7 + index * 0.08, 2.78 + index * 0.08);
        const off = index < LIT_GROUPS
          ? THREE.MathUtils.smoothstep(time, 3.35 + index * 0.1, 3.42 + index * 0.1) : 0;
        lamp.material.emissiveIntensity = on * (1 - off);
      });
    },
    dispose() {
      for (const mesh of [solid, glass, ground, ...lamps]) {
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
      [sun, ...dome].forEach((light) => light.dispose());
    },
  };
}

export type SchoolScene = ReturnType<typeof createSchoolScene>;
