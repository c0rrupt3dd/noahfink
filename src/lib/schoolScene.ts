import * as THREE from "three";
import type { Daylight } from "./daylight";
import { createFoliage, createRandom, type SchoolModel } from "./schoolModel";

const GROUND = new Set(["lawn", "lawn light", "paving", "asphalt"]);
const SKY_LIGHTS = 8;
const PANE_VALUES = 18;
const LIT_SHARE = 0.16;
const LAMP = new THREE.Color("#ff9a42");

interface Home {
  near: THREE.Vector3;
  viewer: THREE.Vector3;
}

interface Surface {
  ground?: boolean;
  glass?: boolean;
  tree?: boolean;
}

interface Shared {
  glow: { value: THREE.Color };
  cut: { value: number };
  growth: { value: number };
}

// Height above which everything is still pressed flat while the building rises.
const BUILT = 1000;

function grow(shader: THREE.WebGLProgramParametersWithUniforms, { cut, growth }: Shared, tree?: boolean) {
  Object.assign(shader.uniforms, { cut, growth });
  shader.vertexShader = shader.vertexShader
    .replace("#include <common>", `#include <common>
      uniform float cut; uniform float growth;${tree ? " attribute vec3 root;" : ""}`)
    .replace("#include <begin_vertex>", `#include <begin_vertex>
      ${tree ? `float grown = smoothstep(root.z, root.z + 0.25, growth);
      transformed = vec3(mix(root.x, transformed.x, grown), transformed.y * grown, mix(root.y, transformed.z, grown));`
    : "transformed.y -= max(transformed.y - cut, 0.0) * 0.985;"}`);
}

function growing<T extends THREE.Material>(material: T, shared: Shared, tree?: boolean) {
  material.customProgramCacheKey = () => `grow-${tree}`;
  material.onBeforeCompile = (shader) => grow(shader, shared, tree);
  return material;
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

function createMaterial(focus: number, shared: Shared, { ground, glass, tree }: Surface) {
  const material = new THREE.MeshLambertMaterial({
    vertexColors: true, side: THREE.DoubleSide, transparent: true, depthWrite: !ground,
  });
  material.customProgramCacheKey = () => `${focus}-${ground}-${glass}-${tree}`;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.skyGlow = shared.glow;
    if (!ground) grow(shader, shared, tree);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>
        varying vec3 vSpot;${glass ? "\nattribute float pane; attribute float lamp; varying float vPane; varying float vLamp;" : ""}`)
      .replace("#include <project_vertex>", `vSpot = transformed;${glass ? " vPane = pane; vLamp = lamp;" : ""}
        #include <project_vertex>`)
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
        outgoingLight += skyGlow * edge * (0.35 + 0.65 * smoothstep(-0.2, 0.5, rise));
        outgoingLight += vec3(${LAMP.toArray().join(", ")}) * vLamp * 1.3;`;
    } else if (!tree) {
      surface = `
        float worn = noise(vSpot * 0.22) * 0.5 + noise(vSpot * vec3(1.3, 0.5, 1.3)) * 0.32 + noise(vSpot * 4.2) * 0.18;
        outgoingLight *= ${ground ? "0.84 + worn * 0.32" : "0.9 + worn * 0.2"};
        ${ground ? "" : "outgoingLight *= mix(0.72, 1.0, smoothstep(0.0, 2.6, vSpot.y));"}`;
    }
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>
        varying vec3 vSpot; uniform vec3 skyGlow; uniform float cut;${glass ? " varying float vPane; varying float vLamp;" : ""}
        ${NOISE}`)
      // Leaves keep the normal of their crown on both sides.
      .replace("#include <normal_fragment_begin>", tree
        ? "vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;" : "#include <normal_fragment_begin>")
      .replace("#include <opaque_fragment>", `
        ${surface}
        ${ground || tree ? "" : "outgoingLight += vec3(0.6, 0.78, 1.0) * smoothstep(0.55, 0.0, cut - vSpot.y) * step(vSpot.y, cut);"}
        float reach = 1.0 - smoothstep(${(focus * 0.85).toFixed(1)}, ${(focus * 1.7).toFixed(1)}, length(vSpot.xz));
        diffuseColor.a = ${ground ? "reach * reach" : "reach"};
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

// One entry per window. Some light up on their own in the evening, the visitor can
// switch on the rest. The window nearest to home.near that the viewer can see never goes out.
function createWindows(glass: Float32Array, solid: THREE.Mesh, random: () => number, home?: Home) {
  const windows = Array.from({ length: glass.length / PANE_VALUES }, (_, index) => {
    const pane = glass.subarray(index * PANE_VALUES, (index + 1) * PANE_VALUES);
    const [low, high] = [new THREE.Vector3().fromArray(pane), new THREE.Vector3().fromArray(pane, 6)];
    const chance = random();
    return {
      // Off centre, because the frame bars cross the middle.
      spot: low.clone().lerp(high, 0.3),
      centre: low.lerp(high, 0.5),
      on: home && chance < LIT_SHARE ? 2.65 + (chance / LIT_SHARE) * 0.35 : Infinity,
      off: 3.3 + random() * 0.4,
      touched: false,
      level: 0,
    };
  });
  if (home) {
    const ray = new THREE.Raycaster();
    const last = [...windows]
      .sort((a, b) => a.spot.distanceTo(home.near) - b.spot.distanceTo(home.near))
      .slice(0, 40)
      .find(({ spot }) => {
        ray.set(spot.clone().addScaledVector(home.viewer, 0.02), home.viewer);
        return ray.intersectObject(solid).length === 0;
      });
    if (last) {
      last.on = 2.95;
      last.off = Infinity;
    }
  }
  return windows;
}

function createHalos(centres: THREE.Vector3[]) {
  const geometry = new THREE.BufferGeometry().setFromPoints(centres);
  geometry.setAttribute("lamp", new THREE.BufferAttribute(new Float32Array(centres.length), 1));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { tint: { value: LAMP }, scale: { value: 1 } },
    vertexShader: `
      attribute float lamp; varying float vLamp; uniform float scale;
      void main() {
        vLamp = lamp;
        vec4 spot = modelViewMatrix * vec4(position, 1.0);
        spot.xyz -= normalize(spot.xyz) * 1.6;
        gl_Position = projectionMatrix * spot;
        gl_PointSize = lamp > 0.01 ? 8.0 * scale / -spot.z : 0.0;
      }`,
    fragmentShader: `
      varying float vLamp; uniform vec3 tint;
      void main() {
        float edge = max(1.0 - length(gl_PointCoord - 0.5) * 2.0, 0.0);
        gl_FragColor = vec4(tint * edge * edge * edge * vLamp * 0.3, 1.0);
      }`,
  });
  const halos = new THREE.Points(geometry, material);
  halos.frustumCulled = false;
  halos.renderOrder = 1;
  return halos;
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

export function createSchoolScene(model: SchoolModel, focus: number, home?: Home) {
  const scene = new THREE.Scene();
  const random = createRandom(97);
  const shared: Shared = { glow: { value: new THREE.Color() }, cut: { value: BUILT }, growth: { value: 1 } };
  const pick = (test: (name: string) => boolean) => model.groups.filter(({ name }) => test(name));
  const foliage = createFoliage(model.trees);
  const barkColor = pick((name) => name === "trunk")[0]?.color ?? "#4b4038";

  const solid = new THREE.Mesh(
    colored(pick((name) => !GROUND.has(name) && name !== "glass" && name !== "glazing")),
    createMaterial(focus, shared, {}),
  );
  const surfaces = pick((name) => GROUND.has(name)).map(({ color, position }) => ({
    color,
    position: position.map((value, index) => (index % 3 === 1 && value < 0.1 ? 0.02 : value)),
  }));
  const ground = new THREE.Mesh(colored(surfaces), createMaterial(focus, shared, { ground: true }));
  const leaves = new THREE.Mesh(foliage.leaves, createMaterial(focus, shared, { tree: true }));
  leaves.material.color.set("#5f6b45");
  const bark = new THREE.Mesh(foliage.bark, createMaterial(focus, shared, { tree: true }));
  bark.material.vertexColors = false;
  bark.material.color.set(barkColor);
  bark.material.customProgramCacheKey = () => `bark-${focus}`;

  const glassTint = pick((name) => name === "glass")[0];
  const windows = createWindows(glassTint.position, solid, random, home);
  const glass = new THREE.Mesh(
    withPanes(colored([glassTint, ...pick((name) => name === "glazing")]), random),
    createMaterial(focus, shared, { glass: true }),
  );
  const lamp = new THREE.BufferAttribute(new Float32Array(glass.geometry.getAttribute("position").count), 1);
  glass.geometry.setAttribute("lamp", lamp);
  const halos = createHalos(windows.map(({ centre }) => centre));
  const haloLamp = halos.geometry.getAttribute("lamp") as THREE.BufferAttribute;
  solid.geometry.computeBoundingBox();
  const top = solid.geometry.boundingBox?.max.y ?? 20;

  const meshes = [solid, ground, leaves, bark, glass];
  for (const mesh of meshes) {
    const tree = mesh === leaves || mesh === bark;
    mesh.customDepthMaterial = growing(new THREE.MeshDepthMaterial(), shared, tree);
  }
  for (const mesh of meshes) mesh.castShadow = mesh.receiveShadow = true;
  ground.castShadow = false;
  ground.renderOrder = -2;
  // Fills the depth first, so buildings fading out never show their inside
  // and hidden leaves cost nothing.
  const depths = [solid, leaves].map(({ geometry }) => {
    const depth = new THREE.Mesh(geometry, growing(new THREE.MeshBasicMaterial({
      colorWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
    }), shared, geometry === leaves.geometry));
    depth.renderOrder = -1;
    return depth;
  });

  const reach = focus * 1.35;
  const coarse = window.matchMedia("(pointer: coarse)").matches;
  const sun = shadowLight(reach, coarse ? 2048 : 4096, 1.6);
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
  scene.add(...meshes, ...depths, halos, sun, ambient, ...dome);

  const point = new THREE.Vector3();
  const shaded = new THREE.Vector3();
  sun.shadow.autoUpdate = false;
  let turn = 0;

  return {
    scene,
    focus,
    light(day: Daylight) {
      shared.glow.value.copy(day.glow).multiplyScalar(day.glowPower);
      sun.position.copy(day.direction).setLength(reach * 2);
      // The shadow map only follows once the sun has moved by about a fifth of a degree.
      if (shaded.distanceTo(day.direction) > 0.004) {
        shaded.copy(day.direction);
        sun.shadow.needsUpdate = true;
      }
      sun.color.copy(day.sun);
      sun.intensity = day.sunPower;
      ambient.color.copy(day.sky);
      ambient.intensity = day.skyPower * 0.45;
      for (const light of dome) {
        light.color.copy(day.sky);
        light.intensity = day.skyPower * 0.4;
      }
    },
    // 0 is the bare floor plan, 1 the finished building.
    build(growth: number) {
      if (growth === shared.growth.value) return;
      shared.growth.value = growth;
      shared.cut.value = growth >= 1 ? BUILT : growth * (top + 0.6);
      turn += 1;
      sun.shadow.needsUpdate = true;
      dome.forEach((light, index) => {
        if (growth >= 1 || index === turn % dome.length) light.shadow.needsUpdate = true;
      });
    },
    // Advances the window lights and returns whether any of them is still changing.
    glowWindows(time: number, delta: number) {
      let changed = false;
      windows.forEach((window, index) => {
        if (time < 2.55) window.touched = false;
        const goal = window.touched || (time >= window.on && time < window.off) ? 1 : 0;
        if (window.level === goal) return;
        changed = true;
        const step = delta * (goal ? 5 : 2.5);
        window.level = goal ? Math.min(window.level + step, 1) : Math.max(window.level - step, 0);
        lamp.array.fill(window.level, index * 6, index * 6 + 6);
        haloLamp.array[index] = window.level;
      });
      if (changed) lamp.needsUpdate = haloLamp.needsUpdate = true;
      return changed;
    },
    // Switches on the windows around a point on screen, given in pixels.
    touchWindows(camera: THREE.Camera, x: number, y: number, radius: number, width: number, height: number) {
      let found = false;
      for (const window of windows) {
        if (window.touched) continue;
        point.copy(window.centre).project(camera);
        const apart = Math.hypot((point.x + 1) * width / 2 - x, (1 - point.y) * height / 2 - y);
        if (apart > radius) continue;
        window.touched = found = true;
      }
      return found;
    },
    haloScale(pixels: number) {
      halos.material.uniforms.scale.value = pixels;
    },
    dispose() {
      for (const mesh of meshes) {
        mesh.geometry.dispose();
        mesh.material.dispose();
        mesh.customDepthMaterial?.dispose();
      }
      for (const depth of depths) depth.material.dispose();
      halos.geometry.dispose();
      halos.material.dispose();
      for (const light of [sun, ...dome]) light.dispose();
    },
  };
}

export type SchoolScene = ReturnType<typeof createSchoolScene>;
