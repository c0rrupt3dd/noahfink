import * as THREE from "three";

const HOIST = 2.7;
const FLY = HOIST * 2;
// South-westerly wind, the usual one on this coast.
const WIND = Math.atan2(0.66, 0.75);

function createPattern() {
  const canvas = document.createElement("canvas");
  canvas.width = 1024;
  canvas.height = 512;
  const context = canvas.getContext("2d")!;
  context.scale(canvas.width / 60, canvas.height / 30);
  const stroke = (path: string, color: string, width: number) => {
    context.strokeStyle = color;
    context.lineWidth = width;
    context.stroke(new Path2D(path));
  };
  context.fillStyle = "#041450";
  context.fillRect(0, 0, 60, 30);
  stroke("M0,0 L60,30 M60,0 L0,30", "#ffffff", 6);
  context.save();
  // Counterchanged red saltire: each arm shows only one half of its width.
  context.clip(new Path2D("M30,15 h30 v15 z v15 h-30 z h-30 v-15 z v-15 h30 z"));
  stroke("M0,0 L60,30 M60,0 L0,30", "#9c0010", 4);
  context.restore();
  stroke("M30,0 V30 M0,15 H60", "#ffffff", 10);
  stroke("M30,0 V30 M0,15 H60", "#9c0010", 6);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

export function createUnionFlag(top: [x: number, y: number, z: number]) {
  const seconds = { value: 0 };
  const geometry = new THREE.PlaneGeometry(FLY, HOIST, 48, 12).translate(FLY / 2, -HOIST / 2, 0);
  const material = new THREE.MeshLambertMaterial({ map: createPattern(), side: THREE.DoubleSide });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.seconds = seconds;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>
        uniform float seconds;
        float billow(vec2 p) {
          float loose = smoothstep(0.0, 1.0, p.x / ${FLY.toFixed(1)});
          float phase = p.x * 1.75 + p.y * 0.45 - seconds * 4.4;
          return loose * (sin(phase) * 0.55 + sin(phase * 1.7 + p.y * 0.9 + 1.3) * 0.18);
        }`)
      .replace("#include <beginnormal_vertex>", `
        float here = billow(position.xy);
        vec3 objectNormal = normalize(vec3(
          (here - billow(position.xy + vec2(0.05, 0.0))) / 0.05, (here - billow(position.xy + vec2(0.0, 0.05))) / 0.05, 1.0));`)
      .replace("#include <begin_vertex>", `
        float along = position.x / ${FLY.toFixed(1)};
        vec3 transformed = vec3(position.x * 0.95, position.y - along * along * (0.5 + 0.08 * sin(seconds * 1.9)), here);`);
  };
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(...top);
  mesh.rotation.y = WIND;
  mesh.frustumCulled = false;
  return {
    mesh,
    wave(time: number) {
      seconds.value = time;
    },
    dispose() {
      geometry.dispose();
      material.map?.dispose();
      material.dispose();
    },
  };
}
