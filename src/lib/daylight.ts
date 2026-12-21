import * as THREE from "three";

interface Moment {
  time: number;
  azimuth: number;
  height: number;
  sun: THREE.Color;
  sunPower: number;
  sky: THREE.Color;
  skyPower: number;
  glow: THREE.Color;
  glowPower: number;
}

const color = (hex: string) => new THREE.Color(hex);

// One day across the page. Time 0 to 1 is Weinsberg, 1 to 2 Öhringen, 2 to 3 Rossall,
// then night. Azimuth is in degrees from south, positive towards the east.
const DAY: Moment[] = [
  { time: -0.7, azimuth: 104, height: 3, sun: color("#7eb5ff"), sunPower: 0, sky: color("#3168c8"), skyPower: 0, glow: color("#3168c8"), glowPower: 0 },
  { time: -0.05, azimuth: 99, height: 6, sun: color("#a9c8ff"), sunPower: 1.3, sky: color("#3168c8"), skyPower: 0.4, glow: color("#5a95ec"), glowPower: 0 },
  { time: 0.25, azimuth: 88, height: 10, sun: color("#c9dcff"), sunPower: 2.6, sky: color("#3f74d2"), skyPower: 0.55, glow: color("#7eb5ff"), glowPower: 0.55 },
  { time: 0.7, azimuth: 62, height: 26, sun: color("#fff6ea"), sunPower: 3.4, sky: color("#7fa6e6"), skyPower: 0.7, glow: color("#a9ccff"), glowPower: 0.5 },
  { time: 1.45, azimuth: 8, height: 60, sun: color("#ffffff"), sunPower: 2.3, sky: color("#d3dff2"), skyPower: 0.65, glow: color("#dfeaff"), glowPower: 0.22 },
  { time: 1.8, azimuth: -28, height: 40, sun: color("#fff0dc"), sunPower: 2.6, sky: color("#b9c3d8"), skyPower: 0.7, glow: color("#ffe2c0"), glowPower: 0.3 },
  { time: 2.3, azimuth: -38, height: 19, sun: color("#ffc48c"), sunPower: 3.6, sky: color("#6d7ba6"), skyPower: 0.6, glow: color("#ffa65e"), glowPower: 0.55 },
  { time: 2.75, azimuth: -58, height: 8, sun: color("#ff8f4e"), sunPower: 3.4, sky: color("#40558f"), skyPower: 0.45, glow: color("#ff7a3c"), glowPower: 0.6 },
  { time: 3.1, azimuth: -84, height: 2, sun: color("#ff6a34"), sunPower: 0, sky: color("#2a478c"), skyPower: 0.3, glow: color("#5b6fae"), glowPower: 0.3 },
  { time: 3.7, azimuth: -90, height: 2, sun: color("#ff6a34"), sunPower: 0, sky: color("#1c3268"), skyPower: 0.13, glow: color("#1d3b7a"), glowPower: 0.1 },
];

export const DAY_START = DAY[0].time;
export const DAY_END = 3.9;

export function daylightAt(time: number) {
  const next = Math.max(1, DAY.findIndex((moment) => moment.time > time));
  const index = time >= DAY[DAY.length - 1].time ? DAY.length - 1 : next;
  const a = DAY[index - 1];
  const b = DAY[index];
  const mix = THREE.MathUtils.clamp((time - a.time) / (b.time - a.time), 0, 1);
  const lerp = (from: number, to: number) => from + (to - from) * mix;
  const height = THREE.MathUtils.degToRad(lerp(a.height, b.height));
  const azimuth = THREE.MathUtils.degToRad(lerp(a.azimuth, b.azimuth));
  return {
    azimuth,
    direction: new THREE.Vector3(
      Math.sin(azimuth) * Math.cos(height), Math.sin(height), Math.cos(azimuth) * Math.cos(height),
    ),
    sun: a.sun.clone().lerp(b.sun, mix),
    sunPower: lerp(a.sunPower, b.sunPower),
    sky: a.sky.clone().lerp(b.sky, mix),
    skyPower: lerp(a.skyPower, b.skyPower),
    glow: a.glow.clone().lerp(b.glow, mix),
    glowPower: lerp(a.glowPower, b.glowPower),
  };
}

export type Daylight = ReturnType<typeof daylightAt>;
