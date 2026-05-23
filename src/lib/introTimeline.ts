import gsap from "gsap";

export interface IntroTimelineTargets {
  nameLayer: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
}

export function createIntroTimeline(targets: IntroTimelineTargets) {
  gsap.set(targets.nameLayer, { opacity: 0 });
  gsap.set(targets.navyGlow, { opacity: 0 });
  gsap.set(targets.navyBlob, {
    filter: "blur(16px)",
  });

  const timeline = gsap.timeline({ defaults: { ease: "power2.out" } });

  timeline.to({}, { duration: 0.65 });

  timeline.to(
    targets.nameLayer,
    { opacity: 0.88, duration: 2.2, ease: "power1.out" },
    "-=0.1",
  );

  timeline.addLabel("nameFade", "<");

  timeline.to(
    targets.navyGlow,
    { opacity: 0.52, duration: 3.2, ease: "power1.inOut" },
    "nameFade",
  );

  timeline.to(
    targets.navyBlob,
    {
      filter: "blur(10px)",
      duration: 3.6,
      ease: "power1.inOut",
    },
    "nameFade+=0.15",
  );

  return timeline;
}
