import { useEffect, useRef } from "react";
import * as THREE from "three";
import buildingsData from "../data/buildings.json";

interface RoofSpec {
  type: "gable" | "flat" | "spire";
  height?: number;
  ridge?: "x" | "z";
  dormers?: number;
}

type WindowStyle = "gothic" | "lancet" | "tower" | "tall" | "none";

interface Block {
  points: [number, number][];
  h: number;
  roof?: RoofSpec;
  windows?: WindowStyle;
}

interface BuildingEntry {
  id: string;
  blocks: Block[];
}

const LINE_COLOR = 0x2b5fc4;
const FACE_COLOR = 0xa8c8f0;

interface Geo {
  strong: number[];
  detail: number[];
  faces: number[];
}

interface WindowParams {
  floorHeight: number;
  bottom: number;
  top: number;
  width: number;
  step: number;
  margin: number;
}

const WINDOW_PRESETS: Record<WindowStyle, WindowParams | null> = {
  gothic: {
    floorHeight: 3.4,
    bottom: 0.85,
    top: 2.9,
    width: 1.15,
    step: 3.4,
    margin: 1.6,
  },
  lancet: {
    floorHeight: 4.5,
    bottom: 1.2,
    top: 5.2,
    width: 1.0,
    step: 4.0,
    margin: 2.0,
  },
  tall: {
    floorHeight: 4.0,
    bottom: 1.0,
    top: 3.6,
    width: 1.4,
    step: 3.8,
    margin: 1.8,
  },
  tower: {
    floorHeight: 3.6,
    bottom: 0.9,
    top: 2.6,
    width: 0.9,
    step: 2.8,
    margin: 1.0,
  },
  none: null,
};

function centroidOf(points: [number, number][]) {
  let cx = 0;
  let cz = 0;
  for (const [x, z] of points) {
    cx += x;
    cz += z;
  }
  return [cx / points.length, cz / points.length] as [number, number];
}

function bboxOf(points: [number, number][]) {
  const xs = points.map((p) => p[0]);
  const zs = points.map((p) => p[1]);
  return {
    x1: Math.min(...xs),
    x2: Math.max(...xs),
    z1: Math.min(...zs),
    z2: Math.max(...zs),
  };
}

function addFacade(
  geo: Geo,
  p0: [number, number],
  p1: [number, number],
  h: number,
  centroid: [number, number],
  style: WindowStyle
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

  const offset = 0.08;
  const pt = (t: number, y: number) => [
    p0[0] + ux * t + nx * offset,
    y,
    p0[1] + uz * t + nz * offset,
  ];

  geo.strong.push(p0[0], 0, p0[1], p0[0], h, p0[1]);
  geo.strong.push(p0[0], 0, p0[1], p1[0], 0, p1[1]);
  geo.strong.push(p0[0], h, p0[1], p1[0], h, p1[1]);

  geo.faces.push(
    p0[0], 0, p0[1], p1[0], 0, p1[1], p1[0], h, p1[1],
    p0[0], 0, p0[1], p1[0], h, p1[1], p0[0], h, p0[1]
  );

  const preset = WINDOW_PRESETS[style];
  if (!preset) return;

  for (let k = 1; k * preset.floorHeight < h - 0.4; k++) {
    const y = k * preset.floorHeight;
    geo.detail.push(...pt(0.2, y), ...pt(len - 0.2, y));
  }

  if (len < preset.margin * 2 + preset.width) return;

  for (let k = 0; k * preset.floorHeight + preset.top <= h - 0.25; k++) {
    const y0 = k * preset.floorHeight + preset.bottom;
    const y1 = k * preset.floorHeight + preset.top;
    for (
      let t = preset.margin;
      t + preset.width <= len - preset.margin;
      t += preset.step
    ) {
      const a = pt(t, y0);
      const b = pt(t + preset.width, y0);
      const c = pt(t + preset.width, y1);
      const d = pt(t, y1);
      geo.detail.push(...a, ...b, ...b, ...c, ...c, ...d, ...d, ...a);
      if (style === "lancet" || style === "gothic") {
        const peak = pt(t + preset.width * 0.5, y1 + (y1 - y0) * 0.18);
        geo.detail.push(...d, ...peak, ...peak, ...c);
      }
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
  for (let i = 0; i < points.length; i++) {
    const p0 = points[i];
    const p1 = points[(i + 1) % points.length];
    geo.strong.push(p0[0], h, p0[1], p1[0], h, p1[1]);
  }
}

function addGableRoof(geo: Geo, block: Block) {
  const roof = block.roof as RoofSpec;
  const { x1, x2, z1, z2 } = bboxOf(block.points);
  const h = block.h;
  const rh = roof.height ?? 5;
  const ry = h + rh;
  const ridge = roof.ridge ?? "x";

  if (ridge === "x") {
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

    const dormers = roof.dormers ?? 0;
    if (dormers > 0) {
      const span = x2 - x1;
      for (let i = 0; i < dormers; i++) {
        const t = (i + 0.5) / dormers;
        const x = x1 + span * t;
        const half = Math.min(2.4, span / dormers / 2.4);
        const tipY = ry + rh * 0.35;
        geo.strong.push(x - half, h, z1, x, tipY, z1, x, tipY, z1, x + half, h, z1);
        geo.strong.push(x - half, h, z2, x, tipY, z2, x, tipY, z2, x + half, h, z2);
        geo.strong.push(x, tipY, z1, x, tipY, z2);
        geo.faces.push(
          x - half, h, z1, x + half, h, z1, x, tipY, z1,
          x - half, h, z2, x, tipY, z2, x + half, h, z2,
          x - half, h, z1, x, tipY, z1, x, tipY, z2,
          x - half, h, z1, x, tipY, z2, x - half, h, z2,
          x + half, h, z1, x + half, h, z2, x, tipY, z2,
          x + half, h, z1, x, tipY, z2, x, tipY, z1
        );
      }
    }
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

    const dormers = roof.dormers ?? 0;
    if (dormers > 0) {
      const span = z2 - z1;
      for (let i = 0; i < dormers; i++) {
        const t = (i + 0.5) / dormers;
        const z = z1 + span * t;
        const half = Math.min(2.4, span / dormers / 2.4);
        const tipY = ry + rh * 0.35;
        geo.strong.push(x1, h, z - half, x1, tipY, z, x1, tipY, z, x1, h, z + half);
        geo.strong.push(x2, h, z - half, x2, tipY, z, x2, tipY, z, x2, h, z + half);
        geo.strong.push(x1, tipY, z, x2, tipY, z);
        geo.faces.push(
          x1, h, z - half, x1, h, z + half, x1, tipY, z,
          x2, h, z - half, x2, tipY, z, x2, h, z + half,
          x1, h, z - half, x1, tipY, z, x2, tipY, z,
          x1, h, z - half, x2, tipY, z, x2, h, z - half,
          x1, h, z + half, x2, h, z + half, x2, tipY, z,
          x1, h, z + half, x2, tipY, z, x1, tipY, z
        );
      }
    }
  }
}

function addSpireRoof(geo: Geo, block: Block) {
  const roof = block.roof as RoofSpec;
  const { x1, x2, z1, z2 } = bboxOf(block.points);
  const h = block.h;
  const tip = h + (roof.height ?? 4);
  const cx = (x1 + x2) / 2;
  const cz = (z1 + z2) / 2;

  for (const p of block.points) {
    geo.strong.push(p[0], h, p[1], cx, tip, cz);
  }
  for (let i = 0; i < block.points.length; i++) {
    const p0 = block.points[i];
    const p1 = block.points[(i + 1) % block.points.length];
    geo.strong.push(p0[0], h, p0[1], p1[0], h, p1[1]);
    geo.faces.push(p0[0], h, p0[1], p1[0], h, p1[1], cx, tip, cz);
  }
}

function buildBuildingGroup(entry: BuildingEntry): THREE.Group {
  const geo: Geo = { strong: [], detail: [], faces: [] };

  for (const block of entry.blocks) {
    const centroid = centroidOf(block.points);
    const style = block.windows ?? "gothic";
    const n = block.points.length;
    for (let i = 0; i < n; i++) {
      addFacade(
        geo,
        block.points[i],
        block.points[(i + 1) % n],
        block.h,
        centroid,
        style
      );
    }
    const roofType = block.roof?.type ?? "flat";
    if (roofType === "gable") addGableRoof(geo, block);
    else if (roofType === "spire") addSpireRoof(geo, block);
    else addFlatRoof(geo, block.points, block.h);
  }

  const group = new THREE.Group();

  const faceGeometry = new THREE.BufferGeometry();
  faceGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(geo.faces, 3)
  );
  group.add(
    new THREE.Mesh(
      faceGeometry,
      new THREE.MeshBasicMaterial({
        color: FACE_COLOR,
        transparent: true,
        opacity: 0.16,
        side: THREE.DoubleSide,
        depthWrite: false,
      })
    )
  );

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
      opacity: 0.42,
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
  const distance = radius * 1.85 + size.y * 0.55;
  camera.position.set(distance * 0.95, radius * 1.15 + size.y * 0.7, distance);
  camera.lookAt(0, size.y * 0.35, 0);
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
      turntable.rotation.y += dt * 0.28;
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
