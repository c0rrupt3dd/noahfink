import * as THREE from "three";

interface Lettering {
  file: string;
  width: number;
  height: number;
  gate: [x: number, y: number];
}

// Sizes come from scripts/name/bake.py. One unit is the height of a capital letter.
const WIDE: Lettering = { file: "wide", width: 7.525, height: 2.2, gate: [0.087, 0.544] };
const TALL: Lettering = { file: "tall", width: 4.625, height: 3.625, gate: [-0.087, 0.581] };
const MARGIN = 0.6;
const LIFT = 0.22;
const HALF_VIEW = 0.3;
const SUN_DISTANCE = 20;

const { clamp, lerp } = THREE.MathUtils;

const COMMON = `
  uniform sampler2D letters;
  uniform vec2 size;
  uniform vec3 eye;
  uniform vec2 lens;
  uniform float shift;
  uniform vec3 sun;
  uniform float power;
  varying vec2 vPos;

  float letter(vec2 p) {
    vec2 uv = vec2(p.x / size.x + 0.5, (p.y - ${LIFT} + ${MARGIN}) / size.y);
    vec2 beyond = max(abs(uv - 0.5) - 0.5, 0.0) * size;
    return texture2D(letters, clamp(uv, 0.0, 1.0)).r - length(beyond);
  }
  // Bicubic, so the edges stay round when the viewer stands right in front of them.
  float smoothLetter(vec2 p) {
    vec2 uv = vec2(p.x / size.x + 0.5, (p.y - ${LIFT} + ${MARGIN}) / size.y);
    vec2 grid = vec2(textureSize(letters, 0));
    vec2 at = uv * grid - 0.5;
    vec2 f = fract(at);
    at -= f;
    vec2 a = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0;
    vec2 b = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0;
    vec2 d = f * f * f / 6.0;
    vec2 c = 1.0 - a - b - d;
    vec2 low = a + b, high = c + d;
    vec2 p0 = (at - 0.5 + b / low) / grid, p1 = (at + 1.5 + d / high) / grid;
    float value = mix(
      mix(texture2D(letters, vec2(p1.x, p1.y)).r, texture2D(letters, vec2(p0.x, p1.y)).r, low.x),
      mix(texture2D(letters, vec2(p1.x, p0.y)).r, texture2D(letters, vec2(p0.x, p0.y)).r, low.x), low.y);
    return value - length(max(abs(uv - 0.5) - 0.5, 0.0) * size);
  }
  // How much sunlight reaches a point in the room through the letters.
  float sunlit(vec3 p) {
    vec3 q = mix(p, sun, p.z / (p.z - sun.z));
    float soft = 0.006 + 0.021 * p.z;
    return smoothstep(-soft, soft, letter(q.xy));
  }
  vec3 viewRay() { return normalize(vec3(vPos * lens + vec2(0.0, -shift), -1.0)); }
`;

const VERTEX = "varying vec2 vPos; void main() { vPos = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }";

const HAZE = `
  ${COMMON}
  void main() {
    vec3 ray = viewRay();
    float reach = eye.z / -ray.z;
    if (ray.y < 0.0) reach = min(reach, eye.y / -ray.y);
    float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    float sum = 0.0;
    // Steps get shorter towards the wall, where the beams are thin.
    for (int i = 0; i < 48; i++) {
      float u = (float(i) + grain) / 48.0;
      vec3 p = eye + ray * reach * (1.0 - u * u);
      sum += sunlit(p) * exp(-p.z * 0.2) * 2.0 * u;
    }
    float facing = max(dot(ray, normalize(sun - eye)), 0.0);
    gl_FragColor = vec4(vec3(sum * reach / 48.0 * (0.12 + 0.5 * pow(facing, 10.0))), 1.0);
  }`;

const ROOM = `
  ${COMMON}
  uniform sampler2D haze;
  uniform float opacity;
  const vec3 DEEP = vec3(0.03, 0.14, 0.58);
  const vec3 SKY = vec3(0.21, 0.46, 1.0);

  vec3 outside(vec3 ray) {
    vec2 off = ray.xy / -ray.z - (sun.xy - eye.xy) / (eye.z - sun.z);
    float near = exp(-dot(off, off) * 5.0);
    return mix(mix(DEEP, SKY, smoothstep(0.0, 0.5, near)), vec3(1.0), smoothstep(0.35, 0.95, near)) * (0.75 + near * 1.6);
  }
  void main() {
    vec3 ray = viewRay();
    vec3 light = vec3(0.0);
    float wall = eye.z / -ray.z;
    float floorAt = ray.y < 0.0 ? eye.y / -ray.y : 1e5;
    vec2 face = (eye + ray * wall).xy;
    float shape = smoothLetter(face);
    float sharp = max(fwidth(shape), 0.0005) * 0.75;
    if (wall < floorAt) {
      vec2 back = (eye + ray * (wall + 0.13 / -ray.z)).xy;
      float deep = smoothLetter(back);
      float open = smoothstep(-sharp, sharp, shape);
      vec3 side = mix(SKY, vec3(1.0), 0.3) * (0.16 + 0.5 * smoothstep(-0.12, 0.0, deep));
      light = open * mix(side, outside(ray), smoothstep(-sharp, sharp, deep));
      light += (1.0 - open) * SKY * 0.05 * exp(-max(-shape, 0.0) * 7.0);
    } else {
      vec3 p = eye + ray * floorAt;
      float beam = sunlit(p) * exp(-p.z * 0.13);
      light = mix(SKY, vec3(1.0), 0.4 * exp(-p.z * 0.4)) * beam * 1.15;
      vec3 bounce = vec3(ray.x, -ray.y, ray.z);
      vec3 q = p + bounce * (p.z / -bounce.z);
      float rough = 0.02 + p.z * 0.045;
      float mirror = smoothstep(-rough, rough, letter(q.xy));
      light += mirror * outside(bounce) * vec3(0.45, 0.72, 1.0) * (0.015 + 0.25 * pow(1.0 - max(bounce.y, 0.0), 6.0)) * exp(-p.z * 0.25);
      light += SKY * 0.012 * exp(-p.z * 0.4);
    }
    vec2 spread = 1.0 / vec2(textureSize(haze, 0));
    vec2 at = vPos * 0.5 + 0.5;
    float fog = 0.0;
    for (int x = 0; x < 2; x++) for (int y = 0; y < 2; y++)
      fog += texture2D(haze, at + (vec2(x, y) * 2.0 - 1.0) * spread).r * 0.25;
    light += mix(DEEP, SKY, 0.6) * fog * 0.95 + vec3(1.0) * fog * fog * 0.2;
    light = 1.0 - exp(-light * power * 1.5);
    gl_FragColor = vec4(light, opacity);
    #include <colorspace_fragment>
    float dither = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
    gl_FragColor.rgb += dither / 96.0;
  }`;

async function loadField(file: string, signal: AbortSignal) {
  const response = await fetch(`${import.meta.env.BASE_URL}name/${file}.bin`, { signal });
  if (!response.ok || !response.body) throw new Error(`Lettering unavailable: ${file}`);
  const buffer = await new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const [width, height] = new Uint16Array(buffer, 0, 2);
  const steps = new Int16Array(buffer, 4);
  const data = new Uint16Array(steps.length);
  let value = 0;
  steps.forEach((step, index) => {
    value = index % width === 0 ? step : value + step;
    data[index] = THREE.DataUtils.toHalfFloat(value / 20000);
  });
  const texture = new THREE.DataTexture(data, width, height, THREE.RedFormat, THREE.HalfFloatType);
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

// The name as openings in a dark wall. Sunlight falls through the letters into
// the room, and scrolling walks the viewer through one of them into the day.
export function createNameWall(onReady: () => void) {
  const abort = new AbortController();
  const fields = new Map<Lettering, THREE.DataTexture>();
  Promise.all([WIDE, TALL].map(async (lettering) => fields.set(lettering, await loadField(lettering.file, abort.signal))))
    .then(onReady)
    .catch((error) => {
      if (!abort.signal.aborted) console.error("Could not show the name", error);
    });
  const uniforms = {
    letters: { value: null as THREE.Texture | null },
    size: { value: new THREE.Vector2() },
    eye: { value: new THREE.Vector3() },
    lens: { value: new THREE.Vector2() },
    shift: { value: 0 },
    sun: { value: new THREE.Vector3() },
    power: { value: 0 },
    haze: { value: null as THREE.Texture | null },
    opacity: { value: 1 },
  };
  const options = { uniforms, vertexShader: VERTEX, depthTest: false, depthWrite: false };
  const hazeMaterial = new THREE.ShaderMaterial({ ...options, fragmentShader: HAZE });
  const roomMaterial = new THREE.ShaderMaterial({ ...options, fragmentShader: ROOM, transparent: true, toneMapped: false });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), roomMaterial);
  quad.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(quad);
  const camera = new THREE.Camera();
  const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
  uniforms.haze.value = target.texture;

  return {
    get ready() {
      return fields.size === 2;
    },
    // walk runs from 0 (in the room) to 1 (inside the letter), light is -1 to 1 on both axes.
    render(renderer: THREE.WebGLRenderer, view: { walk: number; opacity: number; power: number; light: THREE.Vector2 }) {
      const pixels = renderer.getDrawingBufferSize(new THREE.Vector2());
      const aspect = pixels.x / pixels.y;
      const lettering = aspect < 0.9 ? TALL : WIDE;
      const text = lettering.width - MARGIN * 2;
      const middle = LIFT + (lettering.height - MARGIN * 2) / 2;
      const start = Math.max(text / 2 / ((aspect < 0.9 ? 0.74 : 0.62) * HALF_VIEW * aspect), 5.5);
      const near = Math.exp(lerp(Math.log(start), Math.log(0.03), view.walk ** 1.9));
      const left = near / start;
      const [gateX, gateY] = [lettering.gate[0], lettering.gate[1] + LIFT];
      const height = 1.15;
      uniforms.letters.value = fields.get(lettering) ?? null;
      uniforms.size.value.set(lettering.width, lettering.height);
      uniforms.eye.value.set(gateX * (1 - left), lerp(gateY, height, left), near);
      uniforms.lens.value.set(HALF_VIEW * aspect, HALF_VIEW);
      uniforms.shift.value = (0.14 * HALF_VIEW + (height - middle) / start) * clamp(left * 1.2, 0, 1);
      uniforms.sun.value.set(
        view.light.x * 11, middle + SUN_DISTANCE * (0.21 + view.light.y * 0.13), -SUN_DISTANCE,
      );
      uniforms.power.value = view.power;
      uniforms.opacity.value = view.opacity;
      // Beams are soft, so half a point per sample is plenty on dense screens.
      const scale = 0.5 / renderer.getPixelRatio();
      const [width, high] = [Math.ceil(pixels.x * scale), Math.ceil(pixels.y * scale)];
      if (target.width !== width || target.height !== high) target.setSize(width, high);
      quad.material = hazeMaterial;
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
      quad.material = roomMaterial;
      renderer.render(scene, camera);
    },
    dispose() {
      abort.abort();
      for (const texture of fields.values()) texture.dispose();
      quad.geometry.dispose();
      hazeMaterial.dispose();
      roomMaterial.dispose();
      target.dispose();
    },
  };
}
