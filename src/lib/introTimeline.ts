import gsap from "gsap";

export type FontLayerKey = "base" | "garamond" | "italiana" | "mono";

export interface IntroTimelineTargets {
  baseLayer: HTMLElement;
  garamondLayer: HTMLElement;
  italianaLayer: HTMLElement;
  monoLayer: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
}

const layers: Record<FontLayerKey, (t: IntroTimelineTargets) => HTMLElement> = {
  base: (t) => t.baseLayer,
  garamond: (t) => t.garamondLayer,
  italiana: (t) => t.italianaLayer,
  mono: (t) => t.monoLayer,
};

function crossfadeTo(
  timeline: gsap.core.Timeline,
  targets: IntroTimelineTargets,
  from: FontLayerKey,
  to: FontLayerKey,
  position: string | number,
  duration = 0.9,
) {
  timeline.to(
    layers[from](targets),
    { opacity: 0, duration, ease: "power2.inOut" },
    position,
  );
  timeline.to(
    layers[to](targets),
    { opacity: 0.85, duration, ease: "power2.inOut" },
    position,
  );
}

export function createIntroTimeline(targets: IntroTimelineTargets) {
  gsap.set(
    [
      targets.baseLayer,
      targets.garamondLayer,
      targets.italianaLayer,
      targets.monoLayer,
    ],
    { opacity: 0 },
  );
  gsap.set(targets.navyGlow, { opacity: 0 });
  gsap.set(targets.navyBlob, {
    scale: 0.92,
    filter: "blur(110px)",
  });
  gsap.set(document.documentElement, {
    "--dome-spread": "28%",
    "--dome-fade": "52%",
  });

  const timeline = gsap.timeline({ defaults: { ease: "power2.out" } });

  timeline.to({}, { duration: 0.65 });

  timeline.to(
    targets.baseLayer,
    { opacity: 0.85, duration: 2.2, ease: "power1.out" },
    "-=0.1",
  );

  timeline.to(
    targets.navyGlow,
    { opacity: 1, duration: 3.4, ease: "power1.inOut" },
    "<",
  );

  timeline.to(
    targets.navyBlob,
    {
      scale: 1.04,
      filter: "blur(72px)",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "<+0.2",
  );

  timeline.to(
    document.documentElement,
    {
      "--dome-spread": "42%",
      "--dome-fade": "68%",
      duration: 4.2,
      ease: "power1.inOut",
    },
    "<",
  );

  crossfadeTo(timeline, targets, "base", "garamond", "+=0.4");
  crossfadeTo(timeline, targets, "garamond", "italiana", "+=0.15");
  crossfadeTo(timeline, targets, "italiana", "mono", "+=0.1", 0.35);
  crossfadeTo(timeline, targets, "mono", "garamond", "+=0.05", 0.85);

  timeline.to(targets.navyBlob, {
    scale: 1.02,
    duration: 6,
    ease: "sine.inOut",
    repeat: -1,
    yoyo: true,
  });

  timeline.to(
    document.documentElement,
    {
      "--dome-spread": "46%",
      duration: 6,
      ease: "sine.inOut",
      repeat: -1,
      yoyo: true,
    },
    "<",
  );

  return timeline;
}
