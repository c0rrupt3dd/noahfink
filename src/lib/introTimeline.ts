import gsap from "gsap";

export type FontLayerKey = "sfPro" | "inter" | "cursive" | "times";

export interface IntroTimelineTargets {
  sfProLayer: HTMLElement;
  interLayer: HTMLElement;
  cursiveLayer: HTMLElement;
  timesLayer: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
}

const FONT_CYCLE: FontLayerKey[] = ["sfPro", "inter", "cursive", "times"];
const CYCLE_STEP = 0.1;
const CYCLE_ROUNDS = 3;

const layerMap: Record<
  FontLayerKey,
  (targets: IntroTimelineTargets) => HTMLElement
> = {
  sfPro: (t) => t.sfProLayer,
  inter: (t) => t.interLayer,
  cursive: (t) => t.cursiveLayer,
  times: (t) => t.timesLayer,
};

function allLayers(targets: IntroTimelineTargets) {
  return [
    targets.sfProLayer,
    targets.interLayer,
    targets.cursiveLayer,
    targets.timesLayer,
  ];
}

function showLayer(
  timeline: gsap.core.Timeline,
  targets: IntroTimelineTargets,
  key: FontLayerKey,
  position: string | number,
) {
  timeline.set(allLayers(targets), { opacity: 0 }, position);
  timeline.set(layerMap[key](targets), { opacity: 0.88 }, position);
}

function addFastFontCycle(
  timeline: gsap.core.Timeline,
  targets: IntroTimelineTargets,
  startAt: string | number,
) {
  let cursor = startAt;

  for (let round = 0; round < CYCLE_ROUNDS; round += 1) {
    for (const key of FONT_CYCLE) {
      showLayer(timeline, targets, key, cursor);
      cursor = `+=${CYCLE_STEP}`;
    }
  }

  showLayer(timeline, targets, "sfPro", cursor);
}

export function createIntroTimeline(targets: IntroTimelineTargets) {
  gsap.set(allLayers(targets), { opacity: 0 });
  gsap.set(targets.navyGlow, { opacity: 0 });
  gsap.set(targets.navyBlob, {
    scale: 0.96,
    filter: "blur(40px)",
  });
  gsap.set(document.documentElement, {
    "--dome-white": "11%",
    "--dome-mid": "20%",
    "--dome-navy": "31%",
    "--dome-fade": "42%",
  });

  const timeline = gsap.timeline({ defaults: { ease: "power2.out" } });

  timeline.to({}, { duration: 0.65 });

  timeline.to(
    targets.sfProLayer,
    { opacity: 0.88, duration: 2.2, ease: "power1.out" },
    "-=0.1",
  );

  timeline.addLabel("nameFade", "<");

  timeline.to(
    targets.navyGlow,
    { opacity: 1, duration: 3.2, ease: "power1.inOut" },
    "nameFade",
  );

  timeline.to(
    targets.navyBlob,
    {
      scale: 1.06,
      filter: "blur(24px)",
      duration: 3.6,
      ease: "power1.inOut",
    },
    "nameFade+=0.15",
  );

  timeline.to(
    document.documentElement,
    {
      "--dome-white": "13%",
      "--dome-mid": "24%",
      "--dome-navy": "36%",
      "--dome-fade": "48%",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "nameFade",
  );

  addFastFontCycle(timeline, targets, "nameFade+=0.85");

  timeline.to(targets.navyBlob, {
    scale: 1.04,
    duration: 5.5,
    ease: "sine.inOut",
    repeat: -1,
    yoyo: true,
  });

  timeline.to(
    document.documentElement,
    {
      "--dome-white": "14%",
      duration: 5.5,
      ease: "sine.inOut",
      repeat: -1,
      yoyo: true,
    },
    "<",
  );

  return timeline;
}
