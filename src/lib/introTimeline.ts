import gsap from "gsap";

export interface IntroTimelineTargets {
  nameLayer: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
}

export function createIntroTimeline(targets: IntroTimelineTargets) {
  gsap.set(targets.nameLayer, { opacity: 0 });
  gsap.set(targets.navyGlow, { opacity: 0, scaleY: 1 });
  gsap.set(targets.navyBlob, { scaleY: 0.98 });

  const timeline = gsap.timeline({ defaults: { ease: "power2.out" } });

  timeline.to({}, { duration: 0.1 });

  timeline.to(
    targets.nameLayer,
    { opacity: 1, duration: 1.1, ease: "power1.out" },
    "-=0.1",
  );

  timeline.addLabel("nameFade", "<");

  timeline.to(
    targets.navyGlow,
    { opacity: 1, duration: 1.6, ease: "power1.inOut" },
    "nameFade",
  );

  timeline.to(
    targets.navyBlob,
    {
      scaleY: 1,
      duration: 1.6,
      ease: "power1.inOut",
    },
    "nameFade+=0.15",
  );

  return timeline;
}
