import { useEffect, useRef } from "react";
import * as THREE from "three";
import buildings from "../data/buildings.json";

interface SurveyMesh {
  id: string;
  units: "metres";
  faces: number[];
  outlines: number[];
  details: number[];
}

const MODEL_IDS = new Set(buildings.buildings.map((building) => building.id));

function geometry(values: number[]) {
  const result = new THREE.BufferGeometry();
  result.setAttribute("position", new THREE.Float32BufferAttribute(values, 3));
  return result;
}

function createBuilding(data: SurveyMesh) {
  const group = new THREE.Group();
  const shell = geometry(data.faces);
  shell.computeVertexNormals();
  group.add(new THREE.Mesh(shell, new THREE.MeshBasicMaterial({
    color: 0xa8c8f0,
    transparent: true,
    opacity: 0.075,
    depthWrite: false,
    side: THREE.DoubleSide,
  })));
  group.add(new THREE.LineSegments(geometry(data.outlines), new THREE.LineBasicMaterial({
    color: 0x2b5fc4,
    transparent: true,
    opacity: 0.72,
    depthWrite: false,
  })));
  group.add(new THREE.LineSegments(geometry(data.details), new THREE.LineBasicMaterial({
    color: 0x2b5fc4,
    transparent: true,
    opacity: 0.34,
    depthWrite: false,
  })));
  return group;
}

function disposeBuilding(group: THREE.Group) {
  group.traverse((object) => {
    if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments) {
      object.geometry.dispose();
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      materials.forEach((material: THREE.Material) => material.dispose());
    }
  });
}

export function WireframeBuilding({ buildingId }: { buildingId: string }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !MODEL_IDS.has(buildingId)) return;
    const abort = new AbortController();
    let cleanup = () => {};

    async function mount() {
      const response = await fetch(`${import.meta.env.BASE_URL}models/${buildingId}.json`, {
        signal: abort.signal,
      });
      if (!response.ok) throw new Error(`Building model unavailable: ${buildingId}`);
      const data: SurveyMesh = await response.json();
      if (abort.signal.aborted || !container) return;
      if (data.id !== buildingId || data.units !== "metres" ||
        ![data.faces, data.outlines, data.details].every((array) =>
          Array.isArray(array) && array.every(Number.isFinite)) ||
        data.faces.length === 0 || data.faces.length % 9 !== 0 ||
        data.outlines.length % 6 !== 0 || data.details.length % 6 !== 0) {
        throw new Error(`Invalid building geometry: ${buildingId}`);
      }

      const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      container.appendChild(renderer.domElement);
      const scene = new THREE.Scene();
      const building = createBuilding(data);
      scene.add(building);
      const bounds = new THREE.Box3().setFromObject(building);
      const size = bounds.getSize(new THREE.Vector3());
      const center = bounds.getCenter(new THREE.Vector3());
      // Rotate around the surveyed ensemble's centre, without changing its scale.
      building.position.sub(center);
      const turntable = new THREE.Group();
      turntable.add(building);
      scene.add(turntable);
      const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 3000);
      const radius = Math.hypot(size.x, size.z, size.y) / 2;
      const direction = new THREE.Vector3(0.9, 0.85, 1).normalize();
      turntable.rotation.y = buildingId === "rossall" ? 0.4 : -0.3;
      const resize = () => {
        const { clientWidth: width, clientHeight: height } = container;
        if (!width || !height) return;
        renderer.setSize(width, height);
        camera.aspect = width / height;
        const verticalFov = THREE.MathUtils.degToRad(camera.fov);
        const horizontalFov = 2 * Math.atan(Math.tan(verticalFov / 2) * camera.aspect);
        const distance = radius / Math.sin(Math.min(verticalFov, horizontalFov) / 2) * 1.03;
        camera.position.copy(direction).multiplyScalar(distance);
        camera.near = distance / 100;
        camera.far = distance * 5;
        camera.lookAt(0, 0, 0);
        camera.updateProjectionMatrix();
        renderer.render(scene, camera);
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
        if (visible && !document.hidden) {
          if (!reducedMotion.matches) turntable.rotation.y += delta * (buildingId === "rossall" ? 0.035 : 0.28);
          renderer.render(scene, camera);
        }
        frame = requestAnimationFrame(animate);
      };
      frame = requestAnimationFrame(animate);
      cleanup = () => {
        cancelAnimationFrame(frame);
        observer.disconnect();
        intersection.disconnect();
        disposeBuilding(building);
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
    className={`wireframe-building wireframe-building--${buildingId}`}
    ref={containerRef}
    role="img"
    aria-label={`${information?.name ?? buildingId}: architectural wireframe reconstruction`}
    title={information?.credit}
    style={{ pointerEvents: "auto" }}
  />;
}
