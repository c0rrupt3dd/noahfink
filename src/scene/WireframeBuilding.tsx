import { useEffect, useRef } from "react";
import * as THREE from "three";
import buildingsData from "../data/buildings.json";

interface RoofGable {
  type: "gable";
  height: number;
  ridge: "x" | "z";
}

interface Block {
  points: [number, number][];
  h: number;
  roof?: RoofGable;
}

interface BuildingEntry {
  id: string;
  blocks: Block[];
}

const LINE_COLOR = 0x2b5fc4;
const FACE_COLOR = 0xa8c8f0;

const FLOOR_HEIGHT = 3.2;
const WINDOW_BOTTOM = 0.9;
const WINDOW_TOP = 2.5;
const WINDOW_WIDTH = 1.5;
const WINDOW_STEP = 2.7;
const FACADE_MARGIN = 1.2;
const FACADE_OFFSET = 0.1;

interface Geo {
  strong: number[];
  detail: number[];
  faces: number[];
}

function centroidOf(points: [number, number][]) {
  let cx = 0;
  let cz = 0;
  for (const [x, z] of points) {
    cx += x;
    cz += z;
  }
  return [cx / points.length, cz / points.length];
}

function addFacade(
  geo: Geo,
  p0: [number, number],
  p1: [number, number],
  h: number,
  centroid: number[]
) {
  const dx = p1[0] - p0[0];
  const dz = p1[1] - p0[1];
  const len = Math.hypot(dx, dz);
  if (len < 0.01) return;
  const ux = dx / len;
  const uz = dz / len;

  let nx = uz;
  let nz = -ux;
  const midX = (p0[0] + p1[0]) / 2;
  const midZ = (p0[1] + p1[1]) / 2;
  if (
    (midX + nx - centroid[0]) ** 2 + (midZ + nz - centroid[1]) ** 2 <
    (midX - centroid[0]) ** 2 + (midZ - centroid[1]) ** 2
  ) {
    nx = -nx;
    nz = -nz;
  }

  const pt = (t: number, y: number) => [
    p0[0] + ux * t + nx * FACADE_OFFSET,
    y,
    p0[1] + uz * t + nz * FACADE_OFFSET,
  ];

  geo.strong.push(p0[0], 0, p0[1], p0[0], h, p0[1]);
  geo.strong.push(p0[0], 0, p0[1], p1[0], 0, p1[1]);
  geo.strong.push(p0[0], h, p0[1], p1[0], h, p1[1]);

  geo.faces.push(
    p0[0], 0, p0[1], p1[0], 0, p1[1], p1[0], h, p1[1],
    p0[0], 0, p0[1], p1[0], h, p1[1], p0[0], h, p0[1]
  );

  for (let k = 1; k * FLOOR_HEIGHT < h - 0.5; k++) {
    const y = k * FLOOR_HEIGHT;
    geo.detail.push(...pt(0.15, y), ...pt(len - 0.15, y));
  }

  if (len < FACADE_MARGIN * 2 + WINDOW_WIDTH) return;
  for (let k = 0; k * FLOOR_HEIGHT + WINDOW_TOP <= h - 0.3; k++) {
    const y0 = k * FLOOR_HEIGHT + WINDOW_BOTTOM;
    const y1 = k * FLOOR_HEIGHT + WINDOW_TOP;
    for (
      let t = FACADE_MARGIN;
      t + WINDOW_WIDTH <= len - FACADE_MARGIN;
      t += WINDOW_STEP
    ) {
      const a = pt(t, y0);
      const b = pt(t + WINDOW_WIDTH, y0);
      const c = pt(t + WINDOW_WIDTH, y1);
      const d = pt(t, y1);
      geo.detail.push(...a, ...b, ...b, ...c, ...c, ...d, ...d, ...a);
    }
  }
}

function addFlatRoof(geo: Geo, points: [number, number][], h: number) {
  const shape = points.map(([x, z]) => new THREE.Vector2(x, z));
  const tris = THREE.ShapeUtils.triangulateShape(shape, []);
  for (const [a, b, c] of tris) {
    geo.faces.push(
      points[a][0], h, points[a][1],
      points[b][0], h, points[b][1],
      points[c][0], h, points[c][1]
    );
  }
}

function addGableRoof(geo: Geo, block: Block) {
  const xs = block.points.map((p) => p[0]);
  const zs = block.points.map((p) => p[1]);
  const x1 = Math.min(...xs);
  const x2 = Math.max(...xs);
  const z1 = Math.min(...zs);
  const z2 = Math.max(...zs);
  const roof = block.roof as RoofGable;
  const h = block.h;
  const ry = h + roof.height;

  if (roof.ridge === "x") {
    const zc = (z1 + z2) / 2;
    geo.strong.push(x1, ry, zc, x2, ry, zc);
    geo.strong.push(x1, h, z1, x1, ry, zc, x1, h, z2, x1, ry, zc);
    geo.strong.push(x2, h, z1, x2, ry, zc, x2, h, z2, x2, ry, zc);
    geo.faces.push(
      x1, h, z1, x2, h, z1, x2, ry, zc,
      x1, h, z1, x2, ry, zc, x1, ry, zc,
      x1, h, z2, x2, ry, zc, x2, h, z2,
      x1, h, z2, x1, ry, zc, x2, ry, zc,
      x1, h, z1, x1, ry, zc, x1, h, z2,
      x2, h, z1, x2, h, z2, x2, ry, zc
    );
  } else {
    const xc = (x1 + x2) / 2;
    geo.strong.push(xc, ry, z1, xc, ry, z2);
    geo.strong.push(x1, h, z1, xc, ry, z1, x2, h, z1, xc, ry, z1);
    geo.strong.push(x1, h, z2, xc, ry, z2, x2, h, z2, xc, ry, z2);
    geo.faces.push(
      x1, h, z1, xc, ry, z1, xc, ry, z2,
      x1, h, z1, xc, ry, z2, x1, h, z2,
      x2, h, z1, xc, ry, z2, xc, ry, z1,
      x2, h, z1, x2, h, z2, xc, ry, z2,
      x1, h, z1, x2, h, z1, xc, ry, z1,
      x1, h, z2, xc, ry, z2, x2, h, z2
    );
  }
}

function buildBuildingGroup(entry: BuildingEntry): THREE.Group {
  const geo: Geo = { strong: [], detail: [], faces: [] };

  for (const block of entry.blocks) {
    const centroid = centroidOf(block.points);
    const n = block.points.length;
    for (let i = 0; i < n; i++) {
      addFacade(
        geo,
        block.points[i],
        block.points[(i + 1) % n],
        block.h,
        centroid
      );
    }
    if (block.roof?.type === "gable") {
      addGableRoof(geo, block);
    } else {
      addFlatRoof(geo, block.points, block.h);
    }
  }

  const group = new THREE.Group();

  const faceGeometry = new THREE.BufferGeometry();
  faceGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(geo.faces, 3)
  );
  const faceMesh = new THREE.Mesh(
    faceGeometry,
    new THREE.MeshBasicMaterial({
      color: FACE_COLOR,
      transparent: true,
      opacity: 0.18,
      side: THREE.DoubleSide,
      depthWrite: false,
    })
  );
  faceMesh.renderOrder = 0;
  group.add(faceMesh);

  const strongGeometry = new THREE.BufferGeometry();
  strongGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(geo.strong, 3)
  );
  const strongLines = new THREE.LineSegments(
    strongGeometry,
    new THREE.LineBasicMaterial({
      color: LINE_COLOR,
      transparent: true,
      opacity: 0.95,
    })
  );
  strongLines.renderOrder = 2;
  group.add(strongLines);

  const detailGeometry = new THREE.BufferGeometry();
  detailGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(geo.detail, 3)
  );
  const detailLines = new THREE.LineSegments(
    detailGeometry,
    new THREE.LineBasicMaterial({
      color: LINE_COLOR,
      transparent: true,
      opacity: 0.45,
    })
  );
  detailLines.renderOrder = 1;
  group.add(detailLines);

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
  const distance = radius * 2.0 + size.y * 0.6;
  camera.position.set(distance, radius * 1.35 + size.y, distance);
  camera.lookAt(0, size.y * 0.4, 0);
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
        if (obj instanceof THREE.Line || obj instanceof THREE.Mesh) {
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
