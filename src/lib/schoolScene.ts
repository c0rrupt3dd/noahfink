import * as THREE from "three";
import type { Daylight } from "./daylight";
import { createFoliage, createRandom, type SchoolModel } from "./schoolModel";
import { createUnionFlag } from "./unionFlag";

const GROUND = new Set(["lawn", "lawn light", "paving", "asphalt"]);
const GLASS = new Set(["glass", "glazing", "clear"]);
const SKY_LIGHTS = 8;
const PANE_VALUES = 18;
const LIT_GROUPS = 4;
const LIT_SHARE = 0.16;
const LAST_LIGHT_RADIUS = 2;
const LAMP = new THREE.Color("#ff9a42");

interface LastLight {
  near: THREE.Vector3;
  viewer: THREE.Vector3;
}

interface Surface {
  ground?: boolean;
  relief?: boolean;
  clear?: boolean;
  glass?: boolean;
  plain?: boolean;
}

const NOISE = `
  float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
  float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
      mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
  }`;

// Faces have no fixed winding, so the shadow offset is turned towards the light.
const SHADOW_VERTEX = THREE.ShaderChunk.shadowmap_vertex.replace(
  "shadowWorldNormal * directionalLightShadow.shadowNormalBias",
  `shadowWorldNormal * directionalLightShadow.shadowNormalBias * -sign(dot(shadowWorldNormal,
    vec3(directionalShadowMatrix[ i ][0][2], directionalShadowMatrix[ i ][1][2], directionalShadowMatrix[ i ][2][2])))`,
);

function createMaterial(focus: number, glow: { value: THREE.Color }, { ground, relief, glass, clear, plain }: Surface) {
  const material = new THREE.MeshLambertMaterial({
    vertexColors: true, side: plain ? THREE.FrontSide : THREE.DoubleSide, transparent: true, depthWrite: clear ? false : !ground || relief,
  });
  material.customProgramCacheKey = () => `${focus}-${ground}-${glass}-${clear}-${plain}`;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.skyGlow = glow;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>
        varying vec3 vSpot;${glass ? "\nattribute float pane; varying float vPane;" : ""}`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>
        vSpot = position;${glass ? "\nvPane = pane;" : ""}`)
      .replace("#include <shadowmap_vertex>", SHADOW_VERTEX);
    let surface = "";
    if (glass) {
      surface = `
        vec3 eye = normalize(vViewPosition);
        vec3 up = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
        vec3 tilt = normalize(normal + (vec3(fract(vPane * 7.3), fract(vPane * 13.7), fract(vPane * 3.1)) - 0.5) * 0.14);
        float rise = dot(reflect(-eye, tilt), up);
        float edge = 0.1 + 0.9 * pow(1.0 - abs(dot(tilt, eye)), 3.0);
        outgoingLight *= 0.55 + vPane * 0.9;
        outgoingLight += skyGlow * edge * (0.35 + 0.65 * smoothstep(-0.2, 0.5, rise));`;
    } else if (!plain) {
      surface = `
        float worn = noise(vSpot * 0.22) * 0.5 + noise(vSpot * vec3(1.3, 0.5, 1.3)) * 0.32 + noise(vSpot * 4.2) * 0.18;
        outgoingLight *= ${ground ? "0.84 + worn * 0.32" : "0.9 + worn * 0.2"};
        ${ground ? "" : "outgoingLight *= mix(0.72, 1.0, smoothstep(0.0, 2.6, vSpot.y));"}`;
    }
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>
        varying vec3 vSpot; uniform vec3 skyGlow;${glass ? " varying float vPane;" : ""}
        ${NOISE}`)
      .replace("#include <opaque_fragment>", `
        ${surface}
        float reach = 1.0 - smoothstep(${(focus * 0.85).toFixed(1)}, ${(focus * 1.7).toFixed(1)}, length(vSpot.xz));
        diffuseColor.a = ${ground ? "reach * reach" : clear ? "reach * (0.2 + edge * 0.6)" : "reach"};
        #include <opaque_fragment>`);
  };
  return material;
}

function colored(parts: { color: string; position: ArrayLike<number> }[]) {
  const total = parts.reduce((sum, part) => sum + part.position.length, 0);
  const position = new Float32Array(total);
  const color = new Float32Array(total);
  let offset = 0;
  for (const part of parts) {
    position.set(part.position, offset);
    const tint = new THREE.Color(part.color);
    for (let i = 0; i < part.position.length; i += 3) tint.toArray(color, offset + i);
    offset += part.position.length;
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(position, 3));
  geometry.setAttribute("color", new THREE.BufferAttribute(color, 3));
  geometry.computeVertexNormals();
  return geometry;
}

function withPanes(geometry: THREE.BufferGeometry, random: () => number) {
  const values = new Float32Array(geometry.getAttribute("position").count);
  for (let i = 0; i < values.length; i += PANE_VALUES / 3) values.fill(random(), i, i + PANE_VALUES / 3);
  geometry.setAttribute("pane", new THREE.BufferAttribute(values, 1));
  return geometry;
}

// Splits window panes into dark ones and groups that light up in the evening.
// The window nearest to lastLight.near that the viewer can see stays lit until the end.
function sortPanes(glass: Float32Array, solid: THREE.Mesh, random: () => number, lastLight?: LastLight) {
  const panes = Array.from({ length: glass.length / PANE_VALUES }, (_, index) =>
    glass.subarray(index * PANE_VALUES, (index + 1) * PANE_VALUES));
  const groups: number[][] = Array.from({ length: LIT_GROUPS }, () => []);
  const dark: number[] = [];
  const lit = new Set<Float32Array>();
  if (lastLight) {
    const ray = new THREE.Raycaster();
    const nearest = panes
      .map((pane) => ({
        // Off centre, because the frame bars cross the middle.
        pane, centre: new THREE.Vector3(pane[0], pane[1], pane[2]).lerp(new THREE.Vector3(pane[6], pane[7], pane[8]), 0.3),
      }))
      .sort((a, b) => a.centre.distanceTo(lastLight.near) - b.centre.distanceTo(lastLight.near))
      .slice(0, 40);
    const seen = nearest.find(({ centre }) => {
      ray.set(centre.clone().addScaledVector(lastLight.viewer, 0.02), lastLight.viewer);
      return ray.intersectObject(solid).length === 0;
    });
    for (const { pane, centre } of nearest) {
      if (seen && centre.distanceTo(seen.centre) < LAST_LIGHT_RADIUS) lit.add(pane);
    }
  }
  for (const pane of panes) {
    if (lit.has(pane)) continue;
    const chance = random();
    const target = lastLight && chance < LIT_SHARE ? groups[Math.floor((chance / LIT_SHARE) * LIT_GROUPS)] : dark;
    for (const value of pane) target.push(value);
  }
  return { dark, groups, last: Float32Array.from([...lit].flatMap((pane) => [...pane])) };
}

function shadowLight(radius: number, mapSize: number, softness: number) {
  const light = new THREE.DirectionalLight();
  light.castShadow = true;
  light.shadow.mapSize.set(mapSize, mapSize);
  light.shadow.bias = -0.0004;
  light.shadow.normalBias = (radius * 5) / mapSize;
  light.shadow.radius = softness;
  const { camera } = light.shadow;
  camera.left = camera.bottom = -radius;
  camera.right = camera.top = radius;
  camera.near = radius * 0.5;
  camera.far = radius * 4;
  return light;
}

export function createSchoolScene(model: SchoolModel, focus: number, lastLight?: LastLight) {
  const scene = new THREE.Scene();
  const random = createRandom(97);
  const glow = { value: new THREE.Color() };
  const pick = (test: (name: string) => boolean) => model.groups.filter(({ name }) => test(name));
  const foliage = createFoliage(model.trees);
  const barkColor = pick((name) => name === "trunk")[0]?.color ?? "#4b4038";

  const solid = new THREE.Mesh(
    colored([...pick((name) => !GROUND.has(name) && !GLASS.has(name)), { color: barkColor, position: foliage.trunks }]),
    createMaterial(focus, glow, {}),
  );
  const surfaces = pick((name) => GROUND.has(name)).map(({ color, position }) => ({
    color,
    position: position.map((value, index) => (!model.relief && index % 3 === 1 && value < 0.1 ? 0.02 : value)),
  }));
  const ground = new THREE.Mesh(colored(surfaces), createMaterial(focus, glow, { ground: true, relief: model.relief }));
  const leaves = new THREE.Mesh(foliage.leaves, createMaterial(focus, glow, { plain: true }));
  leaves.material.color.set("#5f6b45");

  const glassTint = pick((name) => name === "glass")[0];
  const panes = sortPanes(glassTint.position, solid, random, lastLight);
  const glassMaterial = createMaterial(focus, glow, { glass: true });
  const glass = new THREE.Mesh(
    withPanes(colored([{ color: glassTint.color, position: panes.dark }, ...pick((name) => name === "glazing")]), random),
    glassMaterial,
  );
  const lamps = [...panes.groups, panes.last].filter((values) => values.length).map((position) => {
    const material = createMaterial(focus, glow, { glass: true });
    material.emissive.copy(LAMP);
    return new THREE.Mesh(withPanes(colored([{ color: glassTint.color, position }]), random), material);
  });
  const clear = new THREE.Mesh(
    withPanes(colored(pick((name) => name === "clear")), random), createMaterial(focus, glow, { glass: true, clear: true }),
  );
  const meshes = [solid, ground, leaves, glass, clear, ...lamps];
  for (const mesh of meshes) mesh.castShadow = mesh.receiveShadow = true;
  ground.castShadow = clear.castShadow = false;
  clear.renderOrder = 1;
  ground.renderOrder = -2;
  // Fills the depth first, so buildings fading out never show their inside.
  const depth = new THREE.Mesh(solid.geometry, new THREE.MeshBasicMaterial({
    colorWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
  }));
  depth.renderOrder = -1;

  const reach = focus * 1.35;
  const coarse = window.matchMedia("(pointer: coarse)").matches;
  const sun = shadowLight(reach, coarse ? 2048 : 4096, 1.6);
  sun.shadow.autoUpdate = false;
  const ambient = new THREE.AmbientLight();
  const dome = Array.from({ length: SKY_LIGHTS }, (_, index) => {
    const height = 0.25 + (0.7 * (index + 0.5)) / SKY_LIGHTS;
    const angle = index * 2.39996;
    const flat = Math.sqrt(1 - height * height);
    const light = shadowLight(reach, coarse ? 512 : 1024, 4);
    light.position.set(Math.cos(angle) * flat, height, Math.sin(angle) * flat).setLength(reach * 2);
    light.shadow.autoUpdate = false;
    light.shadow.needsUpdate = true;
    return light;
  });
  scene.add(...meshes, depth, sun, ambient, ...dome);
  const flag = model.flag && createUnionFlag(model.flag);
  if (flag) scene.add(flag.mesh);
  let lightTime = NaN;

  return {
    scene,
    focus,
    wave: flag?.wave,
    light(day: Daylight, time: number) {
      if (time === lightTime) return;
      lightTime = time;
      sun.shadow.needsUpdate = true;
      glow.value.copy(day.glow).multiplyScalar(day.glowPower);
      sun.position.copy(day.direction).setLength(reach * 2);
      sun.color.copy(day.sun);
      sun.intensity = day.sunPower;
      ambient.color.copy(day.sky);
      ambient.intensity = day.skyPower * 0.45;
      for (const light of dome) {
        light.color.copy(day.sky);
        light.intensity = day.skyPower * 0.4;
      }
      lamps.forEach((lamp, index) => {
        const on = THREE.MathUtils.smoothstep(time, 2.65 + index * 0.08, 2.73 + index * 0.08);
        const off = index < LIT_GROUPS
          ? THREE.MathUtils.smoothstep(time, 3.35 + index * 0.1, 3.42 + index * 0.1) : 0;
        lamp.material.emissiveIntensity = on * (1 - off) * 1.3;
      });
    },
    dispose() {
      for (const mesh of meshes) {
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
      depth.material.dispose();
      flag?.dispose();
      for (const light of [sun, ...dome]) light.dispose();
    },
  };
}

export type SchoolScene = ReturnType<typeof createSchoolScene>;
