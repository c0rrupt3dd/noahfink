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
  { time: -0.05, azimuth: 99, height: 6, sun: color("#a9c8ff"), sunPower: 1.8, sky: color("#3168c8"), skyPower: 0.6, glow: color("#7eb5ff"), glowPower: 0.7 },
  { time: 0.25, azimuth: 88, height: 10, sun: color("#c9dcff"), sunPower: 2.6, sky: color("#3f74d2"), skyPower: 0.8, glow: color("#7eb5ff"), glowPower: 0.55 },
  { time: 0.7, azimuth: 62, height: 26, sun: color("#fff6ea"), sunPower: 3.4, sky: color("#7fa6e6"), skyPower: 1, glow: color("#a9ccff"), glowPower: 0.5 },
  { time: 1.45, azimuth: 32, height: 50, sun: color("#fff3df"), sunPower: 4.6, sky: color("#b4cdf2"), skyPower: 0.62, glow: color("#a8c8f5"), glowPower: 0.36 },
  { time: 1.8, azimuth: 2, height: 40, sun: color("#fff0dc"), sunPower: 4.2, sky: color("#b9c3d8"), skyPower: 0.8, glow: color("#ffe2c0"), glowPower: 0.3 },
  { time: 2.3, azimuth: -24, height: 21, sun: color("#ffc48c"), sunPower: 4.4, sky: color("#6d7ba6"), skyPower: 1.25, glow: color("#ffa65e"), glowPower: 0.55 },
  { time: 2.75, azimuth: -46, height: 9, sun: color("#ff8f4e"), sunPower: 4.6, sky: color("#40558f"), skyPower: 1, glow: color("#ff7a3c"), glowPower: 0.6 },
  { time: 3.1, azimuth: -84, height: 2, sun: color("#ff6a34"), sunPower: 0, sky: color("#2a478c"), skyPower: 0.6, glow: color("#5b6fae"), glowPower: 0.3 },
  { time: 3.7, azimuth: -90, height: 2, sun: color("#ff6a34"), sunPower: 0, sky: color("#1c3268"), skyPower: 0.28, glow: color("#1d3b7a"), glowPower: 0.1 },
];

// The room with the name comes before the first light of the day.
export const DAY_START = -1.6;
export const DAY_END = 3.9;

// lead turns the sun by degrees, away from its place at this time of day.
export function daylightAt(time: number, lead = { azimuth: 0, height: 0 }) {
  const next = Math.max(1, DAY.findIndex((moment) => moment.time > time));
  const index = time >= DAY[DAY.length - 1].time ? DAY.length - 1 : next;
  const a = DAY[index - 1];
  const b = DAY[index];
  const mix = THREE.MathUtils.clamp((time - a.time) / (b.time - a.time), 0, 1);
  const lerp = (from: number, to: number) => from + (to - from) * mix;
  const height = THREE.MathUtils.degToRad(Math.max(lerp(a.height, b.height) + lead.height, 2));
  const azimuth = THREE.MathUtils.degToRad(lerp(a.azimuth, b.azimuth) + lead.azimuth);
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
