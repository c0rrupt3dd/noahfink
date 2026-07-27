import { useEffect, useRef } from "react";
import * as THREE from "three";
import buildingsData from "../data/buildings.json";

interface BuildingRing {
  points: [number, number][];
  height: number;
}

interface BuildingEntry {
  id: string;
  rings: BuildingRing[];
}

const LINE_COLOR = 0x1c4f9e;
const FLOOR_COLOR = 0x4a7fc9;
const FLOOR_SPACING = 3;

function buildFloorLines(ring: BuildingRing): THREE.Group {
  const group = new THREE.Group();
  const material = new THREE.LineBasicMaterial({
    color: FLOOR_COLOR,
    transparent: true,
    opacity: 0.4,
  });

  for (let y = FLOOR_SPACING; y < ring.height; y += FLOOR_SPACING) {
    const vertices: number[] = [];
    ring.points.forEach(([x, z]) => {
      vertices.push(x, y, z);
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(vertices, 3)
    );
    group.add(new THREE.LineLoop(geometry, material));
  }

  return group;
}

function buildVertexPoints(ring: BuildingRing): THREE.Points {
  const vertices: number[] = [];
  ring.points.forEach(([x, z]) => {
    vertices.push(x, 0, z, x, ring.height, z);
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(vertices, 3)
  );
  return new THREE.Points(
    geometry,
    new THREE.PointsMaterial({
      color: LINE_COLOR,
      size: 3,
      sizeAttenuation: false,
      transparent: true,
      opacity: 0.9,
    })
  );
}

function buildBuildingGroup(entry: BuildingEntry): THREE.Group {
  const group = new THREE.Group();

  for (const ring of entry.rings) {
    const shape = new THREE.Shape();
    ring.points.forEach(([x, z], i) => {
      if (i === 0) shape.moveTo(x, z);
      else shape.lineTo(x, z);
    });
    shape.closePath();

    const geometry = new THREE.ExtrudeGeometry(shape, {
      depth: ring.height,
      bevelEnabled: false,
    });
    geometry.rotateX(-Math.PI / 2);

    const edges = new THREE.EdgesGeometry(geometry, 1);
    const lines = new THREE.LineSegments(
      edges,
      new THREE.LineBasicMaterial({
        color: LINE_COLOR,
        transparent: true,
        opacity: 0.95,
      })
    );

    geometry.dispose();
    group.add(lines, buildFloorLines(ring), buildVertexPoints(ring));
  }

  const box = new THREE.Box3().setFromObject(group);
  const center = box.getCenter(new THREE.Vector3());
  group.children.forEach((child) => {
    child.position.set(-center.x, -box.min.y, -center.z);
  });

  return group;
}

function fitCamera(camera: THREE.PerspectiveCamera, group: THREE.Group) {
  const box = new THREE.Box3().setFromObject(group);
  const size = box.getSize(new THREE.Vector3());
  const radius = Math.max(size.x, size.z) * 0.5;
  const distance = radius * 2.1 + size.y * 0.6;
  camera.position.set(distance, radius * 1.1 + size.y * 0.7, distance);
  camera.lookAt(0, size.y * 0.45, 0);
  camera.near = distance / 100;
  camera.far = distance * 10;
  camera.updateProjectionMatrix();
}

export function WireframeBuilding({ buildingId }: { buildingId: string }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    const entry = (buildingsData.buildings as BuildingEntry[]).find(
      (b) => b.id === buildingId
    );
    if (!container || !entry) return;

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, 1, 1, 2000);

    const turntable = new THREE.Group();
    const building = buildBuildingGroup(entry);
    turntable.add(building);

    scene.add(turntable);
    fitCamera(camera, building);

    const resize = () => {
      const { clientWidth: w, clientHeight: h } = container;
      if (w === 0 || h === 0) return;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(container);

    let raf = 0;
    let last = performance.now();
    const animate = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      turntable.rotation.y += dt * 0.35;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(animate);
    };
    raf = requestAnimationFrame(animate);

    return () => {
      cancelAnimationFrame(raf);
      observer.disconnect();
      scene.traverse((obj) => {
        if (
          obj instanceof THREE.Line ||
          obj instanceof THREE.Points ||
          obj instanceof THREE.Mesh
        ) {
          obj.geometry.dispose();
          (obj.material as THREE.Material).dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [buildingId]);

  return <div className="wireframe-building" ref={containerRef} aria-hidden />;
}
