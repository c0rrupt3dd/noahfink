import * as THREE from "three";

export interface SchoolModel {
  groups: { name: string; color: string; position: Float32Array }[];
  trees: [x: number, z: number, radius: number, height: number, base?: number][];
  relief: boolean;
  flag?: [x: number, y: number, z: number];
}

interface Header {
  precision: number;
  trees: SchoolModel["trees"];
  relief?: boolean;
  flag?: SchoolModel["flag"];
  groups: { name: string; color: string; count: number }[];
}

// Bundled so every new model gets a new file name and browsers never show a stale one.
const files = import.meta.glob<string>("../assets/models/*.bin", { query: "?url", import: "default", eager: true });

export async function loadSchool(id: string, signal: AbortSignal): Promise<SchoolModel> {
  const response = await fetch(files[`../assets/models/${id}.bin`], { signal });
  if (!response.ok || !response.body) throw new Error(`Model unavailable: ${id}`);
  const buffer = await new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const length = new DataView(buffer).getUint32(0, true);
  const header: Header = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, length)));
  let offset = 4 + length;
  const groups = header.groups.map(({ name, color, count }) => {
    const position = Float32Array.from(new Int16Array(buffer, offset, count), (value) => value * header.precision);
    offset += count * 2;
    return { name, color, position };
  });
  return { groups, trees: header.trees, relief: header.relief ?? false, flag: header.flag };
}

export function createRandom(seed: number) {
  let state = seed;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

// Foliage as small leaf clusters on a few overlapping crowns. Normals point away
// from the crown so the light wraps around it instead of flickering per leaf.
export function createFoliage(trees: SchoolModel["trees"]) {
  const random = createRandom(4711);
  const position: number[] = [];
  const normal: number[] = [];
  const color: number[] = [];
  const trunks: number[] = [];
  const point = new THREE.Vector3();
  const away = new THREE.Vector3();
  const u = new THREE.Vector3();
  const v = new THREE.Vector3();
  for (const [x, z, radius, height, base = 0] of trees) {
    const shrub = height < 3;
    const crown = shrub ? height * 0.5 : height * 0.62;
    const tone = 0.8 + random() * 0.4;
    const lobes = Array.from({ length: shrub ? 1 : 7 }, (_, index) => {
      const angle = index * 2.4 + random();
      const spread = index === 0 || shrub ? 0 : radius * (0.35 + random() * 0.2);
      return {
        centre: new THREE.Vector3(
          x + Math.cos(angle) * spread, base + crown + (random() - 0.35) * height * (shrub ? 0 : 0.3), z + Math.sin(angle) * spread),
        size: radius * (index === 0 ? 0.78 : 0.42 + random() * 0.18),
      };
    });
    const count = Math.round(shrub ? 260 : 1200 + radius * 560);
    for (let i = 0; i < count; i += 1) {
      const lobe = lobes[i % lobes.length];
      away.set(random() - 0.5, random() - 0.42, random() - 0.5).normalize();
      point.copy(lobe.centre).addScaledVector(away, lobe.size * (0.62 + random() * 0.44));
      if (point.y < base + 0.2) continue;
      u.set(random() - 0.5, random() - 0.5, random() - 0.5).cross(away).normalize();
      v.crossVectors(away, u).addScaledVector(away, random() - 0.5).normalize();
      const leaf = (shrub ? 0.1 : 0.12) + random() * 0.14;
      const corners = [[-1, -0.6], [1, -0.4], [0.2, 1]].map(([a, b]) => point.clone()
        .addScaledVector(u, a * leaf).addScaledVector(v, b * leaf));
      away.y += 0.25;
      away.normalize();
      const shade = tone * (0.7 + random() * 0.6) * (0.72 + 0.35 * THREE.MathUtils.clamp((point.y - base - crown) / radius + 0.5, 0, 1));
      for (const order of [[0, 1, 2], [0, 2, 1]]) {
        for (const corner of order) {
          position.push(...corners[corner].toArray());
          normal.push(away.x, away.y, away.z);
          color.push(shade, shade, shade);
        }
      }
    }
    if (shrub) continue;
    const thick = 0.12 + radius * 0.035;
    const branches = [new THREE.Vector3(x, base + crown, z), ...lobes.slice(1, 5).map((lobe) => lobe.centre)];
    branches.forEach((end, index) => {
      const start = new THREE.Vector3(x, base + (index === 0 ? 0 : crown * 0.5), z);
      const wide = index === 0 ? thick : thick * 0.45;
      for (let side = 0; side < 5; side += 1) {
        const [a, b] = [side, side + 1].map((step) => (step * Math.PI * 2) / 5);
        const ring = (base: THREE.Vector3, angle: number, size: number) =>
          [base.x + Math.cos(angle) * size, base.y, base.z + Math.sin(angle) * size];
        const [p, q, r, s] = [ring(start, a, wide), ring(start, b, wide), ring(end, b, wide * 0.5), ring(end, a, wide * 0.5)];
        trunks.push(...p, ...q, ...r, ...p, ...r, ...s);
      }
    });
  }
  const leaves = new THREE.BufferGeometry();
  leaves.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  leaves.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
  leaves.setAttribute("color", new THREE.Float32BufferAttribute(color, 3));
  return { leaves, trunks: new Float32Array(trunks) };
}
