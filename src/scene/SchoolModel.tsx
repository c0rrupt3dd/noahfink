import { useEffect, useRef } from "react";
import * as THREE from "three";
import buildings from "../data/buildings.json";

interface ModelData {
  id: string;
  units: "metres";
  solid: number[];
  glass: number[];
}

const START_ANGLE: Record<string, number> = { jkg: 0.6, ksoe: 2.4, rossall: 0.9 };
const ELEVATION: Record<string, number> = { jkg: 0.52, ksoe: 0.5, rossall: 0.62 };
const ORBIT_SPEED = 0.09;
const SKY_LIGHTS = 8;
const SUN_HEIGHT = 0.95;

function geometry(values: number[]) {
  const result = new THREE.BufferGeometry();
  result.setAttribute("position", new THREE.Float32BufferAttribute(values, 3));
  result.computeVertexNormals();
  return result;
}

function shadowLight(direction: THREE.Vector3, intensity: number, radius: number, mapSize: number) {
  const light = new THREE.DirectionalLight(0xffffff, intensity);
  light.position.copy(direction).multiplyScalar(radius * 2);
  light.castShadow = true;
  light.shadow.mapSize.set(mapSize, mapSize);
  light.shadow.bias = -0.001;
  light.shadow.normalBias = (radius * 4) / mapSize;
  const { camera } = light.shadow;
  camera.left = camera.bottom = -radius;
  camera.right = camera.top = radius;
  camera.near = radius * 0.5;
  camera.far = radius * 3.5;
  return light;
}

// One sun that follows the viewer plus a fixed dome of dim lights for soft
// contact shadows. The dome's shadow maps render only once.
function createLights(radius: number) {
  const lights = [
    shadowLight(new THREE.Vector3(0, SUN_HEIGHT, 1).normalize(), 1.6, radius, 2048),
  ];
  lights[0].shadow.radius = 2;
  for (let i = 0; i < SKY_LIGHTS; i += 1) {
    const height = 0.3 + (0.62 * (i + 0.5)) / SKY_LIGHTS;
    const angle = i * 2.39996;
    const flat = Math.sqrt(1 - height * height);
    const sky = shadowLight(
      new THREE.Vector3(Math.cos(angle) * flat, height, Math.sin(angle) * flat),
      0.3, radius, 512,
    );
    sky.shadow.autoUpdate = false;
    sky.shadow.needsUpdate = true;
    sky.shadow.radius = 4;
    lights.push(sky);
  }
  return lights;
}

// Transparent where fully lit, dark where shaded: the model stands on the card itself.
function createGround(radius: number, lights: THREE.DirectionalLight[]) {
  const unshaded = lights.reduce(
    (sum, light) => sum + light.intensity * light.position.clone().normalize().y, 0,
  ) / Math.PI;
  const material = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, depthWrite: false });
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <opaque_fragment>",
      `float shade = 1.0 - clamp(reflectedLight.directDiffuse.r / ${unshaded.toFixed(5)}, 0.0, 1.0);
      gl_FragColor = vec4(vec3(0.03), shade * 0.62);`,
    );
  };
  const ground = new THREE.Mesh(new THREE.CircleGeometry(radius * 1.6, 64), material);
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  return ground;
}

export function SchoolModel({ buildingId }: { buildingId: string }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const abort = new AbortController();
    let cleanup = () => {};

    async function mount() {
      const response = await fetch(`${import.meta.env.BASE_URL}models/${buildingId}.json`, {
        signal: abort.signal,
      });
      if (!response.ok) throw new Error(`Building model unavailable: ${buildingId}`);
      const data: ModelData = await response.json();
      if (abort.signal.aborted || !container) return;

      const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFShadowMap;
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      const solid = new THREE.Mesh(geometry(data.solid), new THREE.MeshLambertMaterial({
        color: 0xf4f1ea, side: THREE.DoubleSide,
      }));
      const glass = new THREE.Mesh(geometry(data.glass), new THREE.MeshLambertMaterial({
        color: 0x59616b, side: THREE.DoubleSide,
      }));
      for (const mesh of [solid, glass]) {
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        scene.add(mesh);
      }
      solid.geometry.computeBoundingBox();
      const size = solid.geometry.boundingBox!.getSize(new THREE.Vector3());
      const radius = Math.hypot(size.x, size.z, size.y) / 2;
      const lights = createLights(radius * 1.1);
      const ground = createGround(radius, lights);
      scene.add(...lights, ground, new THREE.AmbientLight(0xffffff, 0.85));

      const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 3000);
      const target = new THREE.Vector3(0, size.y * 0.2, 0);
      const elevation = ELEVATION[buildingId];
      let angle = START_ANGLE[buildingId];
      let distance = 1;
      const render = () => {
        camera.position.set(
          Math.sin(angle) * Math.cos(elevation),
          Math.sin(elevation),
          Math.cos(angle) * Math.cos(elevation),
        ).multiplyScalar(distance).add(target);
        camera.lookAt(target);
        const sun = angle - 0.65;
        lights[0].position.set(Math.sin(sun), SUN_HEIGHT, Math.cos(sun)).setLength(radius * 2.2);
        renderer.render(scene, camera);
      };
      const resize = () => {
        const { clientWidth: width, clientHeight: height } = container;
        if (!width || !height) return;
        renderer.setSize(width, height);
        camera.aspect = width / height;
        const halfFov = THREE.MathUtils.degToRad(camera.fov / 2);
        const spread = Math.hypot(size.x, size.z) / 2;
        const rise = spread * Math.sin(elevation) + (size.y / 2) * Math.cos(elevation);
        distance = Math.max(rise, spread / camera.aspect) / Math.tan(halfFov) + spread * Math.cos(elevation) * 0.6;
        camera.near = distance / 10;
        camera.far = distance * 3;
        camera.updateProjectionMatrix();
        render();
      };
      const observer = new ResizeObserver(resize);
      observer.observe(container);
      resize();

      let visible = true;
      const intersection = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
      intersection.observe(container);
      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
      let frame = 0;
      let last = performance.now();
      const animate = (now: number) => {
        const delta = Math.min((now - last) / 1000, 0.1);
        last = now;
        if (visible && !document.hidden && !reducedMotion.matches) {
          angle += delta * ORBIT_SPEED;
          render();
        }
        frame = requestAnimationFrame(animate);
      };
      frame = requestAnimationFrame(animate);
      cleanup = () => {
        cancelAnimationFrame(frame);
        observer.disconnect();
        intersection.disconnect();
        for (const mesh of [solid, glass, ground]) {
          mesh.geometry.dispose();
          mesh.material.dispose();
        }
        lights.forEach((light) => light.dispose());
        renderer.dispose();
        renderer.domElement.remove();
      };
    }
    void mount().catch((error: unknown) => {
      if (!abort.signal.aborted) console.error("Could not render school model", error);
    });
    return () => { abort.abort(); cleanup(); };
  }, [buildingId]);

  const information = buildings.buildings.find((building) => building.id === buildingId);
  return <div
    className="school-model"
    ref={containerRef}
    role="img"
    aria-label={`Architectural model of ${information?.name ?? buildingId}`}
    title={information?.credit}
    style={{ pointerEvents: "auto" }}
  />;
}
