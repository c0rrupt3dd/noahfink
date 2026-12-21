import * as THREE from "three";
import { chapters } from "../data/chapters";
import { DAY_END, DAY_START, daylightAt, type Daylight } from "./daylight";
import { createNameWall } from "./nameWall";
import { loadSchool } from "./schoolModel";
import { createSchoolScene, type SchoolScene } from "./schoolScene";

// Viewer position per school: angle from south towards east, and height, in radians.
// Focus is the radius in metres that has to stay in frame.
const VIEWS = [
  { angle: -0.1, height: 0.42, focus: 53 },
  { angle: -0.32, height: 0.48, focus: 47 },
  { angle: 1.3, height: 0.4, focus: 78 },
];
const TURN = 0.22;
const TRAVEL = 0.3;
const HOME = new THREE.Vector3(60, 8, -39);

const { clamp, smoothstep, degToRad, damp } = THREE.MathUtils;

function viewDirection(index: number, time: number) {
  const { angle, height } = VIEWS[index];
  const turned = angle + (clamp(time, -0.5, DAY_END) - index - 0.5) * TURN;
  return new THREE.Vector3(
    Math.sin(turned) * Math.cos(height), Math.sin(height), Math.cos(turned) * Math.cos(height),
  );
}

function createHorizon() {
  const material = new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: { tint: { value: new THREE.Color() }, power: { value: 0 }, side: { value: 0 } },
    vertexShader: "varying vec2 vPos; void main() { vPos = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
    fragmentShader: `
      varying vec2 vPos; uniform vec3 tint; uniform float power; uniform float side;
      void main() {
        float fall = pow(smoothstep(0.35, 1.08, vPos.y), 4.0);
        float focus = exp(-pow((vPos.x - 0.5 - side * 0.45) * 1.5, 2.0));
        vec3 light = tint * fall * mix(0.25, 1.0, focus) * power;
        float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
        gl_FragColor = vec4(light, 1.0);
        #include <colorspace_fragment>
        gl_FragColor.rgb += grain / 128.0 * step(0.002, power);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  mesh.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(mesh);
  return { scene, mesh, material };
}

export interface DayStageTargets {
  section: HTMLElement;
  stage: HTMLElement;
  captions: HTMLElement[];
  closing: HTMLElement | null;
  title: HTMLElement;
}

export function createDayStage({ section, stage, captions, closing, title }: DayStageTargets) {
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const abort = new AbortController();
  const schools: (SchoolScene | undefined)[] = [];
  const horizon = createHorizon();
  const camera = new THREE.PerspectiveCamera(24, 1, 1, 3000);
  let renderer: THREE.WebGLRenderer | undefined;
  let nameWall: ReturnType<typeof createNameWall> | undefined;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setClearColor(0x000000);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.autoClear = false;
    renderer.toneMapping = THREE.AgXToneMapping;
    renderer.toneMappingExposure = 1.9;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.domElement.setAttribute("aria-hidden", "true");
    stage.prepend(renderer.domElement);
    nameWall = createNameWall(() => wake());
    title.classList.add("day__title--drawn");
  } catch (error) {
    console.error("WebGL is unavailable, showing text only", error);
  }

  const readTime = () => {
    const rect = section.getBoundingClientRect();
    const travel = section.offsetHeight - stage.offsetHeight;
    return clamp(DAY_START + (-rect.top / travel) * (DAY_END - DAY_START), DAY_START, DAY_END);
  };

  const drawSchool = (index: number, offset: number, time: number, width: number, height: number) => {
    const school = schools[index];
    if (!renderer || !school) return;
    const aspect = width / height;
    const portrait = aspect < 1;
    const spread = school.focus;
    const rise = spread * Math.sin(VIEWS[index].height) + 7;
    const distance = Math.max(rise * 1.3, (spread / aspect) * (portrait ? 0.95 : 1.15)) /
      Math.tan(degToRad(camera.fov / 2)) + spread * 0.4;
    const direction = viewDirection(index, time);
    const right = new THREE.Vector3(direction.z, 0, -direction.x).normalize();
    const shift = offset * (spread * 1.7 + distance * Math.tan(degToRad(camera.fov / 2)) * aspect);
    const target = new THREE.Vector3(0, 4, 0).addScaledVector(right, shift);
    camera.aspect = aspect;
    camera.near = distance / 10;
    camera.far = distance * 4;
    camera.position.copy(target).addScaledVector(direction, distance);
    camera.lookAt(target);
    camera.setViewOffset(width, height, portrait ? 0 : -width * 0.1, height * 0.07, width, height);
    renderer.clearDepth();
    renderer.render(school.scene, camera);
  };

  // Where the light behind the name stands, -1 to 1 on both axes.
  const wanted = new THREE.Vector2(-0.35, 0);
  const light = reducedMotion.matches ? wanted.clone() : new THREE.Vector2(-1.3, -0.6);
  let steered = false;
  let power = reducedMotion.matches ? 1 : 0;

  const render = (time: number) => {
    let position = 0;
    for (let border = 1; border < chapters.length; border += 1) {
      position += reducedMotion.matches
        ? Number(time >= border)
        : smoothstep(time, border - TRAVEL, border + TRAVEL);
    }
    captions.forEach((caption, index) => {
      const start = index === 0 ? smoothstep(time, -0.15, 0.1) : smoothstep(time, index + 0.12, index + 0.3);
      const end = 1 - smoothstep(time, index + (index === 2 ? 0.95 : 0.72), index + (index === 2 ? 1.15 : 0.88));
      caption.style.opacity = String(start * end);
      caption.style.visibility = start * end > 0 ? "visible" : "hidden";
    });
    stage.style.setProperty("--shade", String(smoothstep(time, -0.05, 0.25)));
    if (closing) {
      const shown = smoothstep(time, 3.65, 3.85);
      closing.style.opacity = String(shown);
      closing.style.visibility = shown > 0 ? "visible" : "hidden";
    }
    const { clientWidth: width, clientHeight: height } = stage;
    if (!renderer || !width || !height) return;
    const day = daylightAt(time);
    const uniforms = horizon.material.uniforms;
    uniforms.tint.value.copy(day.glow);
    uniforms.power.value = day.glowPower;
    const sunSide = (index: number) => {
      const view = viewDirection(index, time);
      return Math.sin(day.azimuth - Math.atan2(view.x, view.z));
    };
    const from = Math.floor(position);
    const to = Math.min(from + 1, chapters.length - 1);
    uniforms.side.value = THREE.MathUtils.lerp(sunSide(from), sunSide(to), position - from);
    renderer.clear();
    const veil = 1 - smoothstep(time, -0.12, 0.2);
    if (nameWall && veil > 0) {
      const walk = clamp((time - DAY_START) / (-0.15 - DAY_START), 0, 1);
      if (veil < 1) drawDay(time, position, day, width, height);
      nameWall.render(renderer, { walk, opacity: veil, power: power * power * (3 - 2 * power), light });
      return;
    }
    drawDay(time, position, day, width, height);
  };

  const drawDay = (time: number, position: number, day: Daylight, width: number, height: number) => {
    if (!renderer) return;
    renderer.render(horizon.scene, camera);
    chapters.forEach((_, index) => {
      const offset = position - index;
      if (Math.abs(offset) >= 0.98) return;
      schools[index]?.light(day, time);
      drawSchool(index, offset, time, width, height);
    });
  };

  let current = readTime();
  let frame = 0;
  let last = 0;
  let pace = 1 / 60;
  let sharpness = Math.min(window.devicePixelRatio, 2);
  // Trades sharpness for smoothness on devices that cannot keep up.
  const keepPace = (delta: number) => {
    pace += (delta - pace) * 0.05;
    if (!renderer || pace < 1 / 40 || sharpness <= 1) return;
    sharpness = Math.max(sharpness - 0.25, 1);
    pace = 1 / 60;
    renderer.setPixelRatio(sharpness);
    renderer.setSize(stage.clientWidth, stage.clientHeight);
  };
  const step = (now: number) => {
    const target = readTime();
    const delta = Math.min((now - last) / 1000, 0.1);
    last = now;
    if (schools.filter(Boolean).length === chapters.length) keepPace(delta);
    const still = reducedMotion.matches;
    current = still || Math.abs(target - current) < 0.0004
      ? target : current + (target - current) * (1 - Math.exp(-delta * 6));
    if (nameWall?.ready) power = Math.min(power + delta / 2.8, 1);
    const inRoom = current < 0.2;
    const drift = steered ? 0 : Math.sin(now / 3800) * 0.45;
    light.x = still ? wanted.x : damp(light.x, wanted.x + drift, 2.6, delta);
    light.y = still ? wanted.y : damp(light.y, wanted.y, 2.6, delta);
    render(current);
    const settled = current === target && (!inRoom || (power === 1 && (still || (steered && light.distanceTo(wanted) < 0.002))));
    frame = settled ? 0 : requestAnimationFrame(step);
  };
  const wake = () => {
    if (frame) return;
    last = performance.now();
    frame = requestAnimationFrame(step);
  };
  const onScroll = () => {
    if (current !== readTime()) wake();
  };

  const onPointerMove = (event: PointerEvent) => {
    if (current > 0) return;
    const { left, top, width, height } = stage.getBoundingClientRect();
    wanted.set(((event.clientX - left) / width) * 2 - 1, 1 - ((event.clientY - top) / height) * 2);
    steered = true;
    wake();
  };
  const resize = () => {
    renderer?.setSize(stage.clientWidth, stage.clientHeight);
    render(current);
  };
  const observer = new ResizeObserver(resize);
  observer.observe(stage);
  window.addEventListener("scroll", onScroll, { passive: true });
  stage.addEventListener("pointermove", onPointerMove);

  if (renderer) {
    chapters.forEach(async ({ id }, index) => {
      try {
        const model = await loadSchool(id, abort.signal);
        if (abort.signal.aborted) return;
        const school = createSchoolScene(model, VIEWS[index].focus, id === "rossall"
          ? { near: HOME, viewer: viewDirection(index, DAY_END) } : undefined);
        school.light(daylightAt(index + 0.5), index + 0.5);
        await renderer.compileAsync(school.scene, camera);
        if (abort.signal.aborted) {
          school.dispose();
          return;
        }
        schools[index] = school;
        // Draw once ahead of time, so the first scroll past a school does not stall.
        drawSchool(index, 0, index + 0.5, stage.clientWidth, stage.clientHeight);
        wake();
      } catch (error) {
        if (!abort.signal.aborted) console.error("Could not show school model", error);
      }
    });
  }

  return () => {
    abort.abort();
    cancelAnimationFrame(frame);
    observer.disconnect();
    window.removeEventListener("scroll", onScroll);
    stage.removeEventListener("pointermove", onPointerMove);
    nameWall?.dispose();
    title.classList.remove("day__title--drawn");
    schools.forEach((school) => school?.dispose());
    horizon.mesh.geometry.dispose();
    horizon.material.dispose();
    renderer?.dispose();
    renderer?.domElement.remove();
  };
}
