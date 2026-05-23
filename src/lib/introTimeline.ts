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
    xPercent: -50,
    scale: 0.98,
    filter: "blur(34px)",
  });
  gsap.set(document.documentElement, {
    "--dome-blue-bottom": "8%",
    "--dome-white-start": "11%",
    "--dome-white-end": "20%",
    "--dome-blue-top": "32%",
    "--dome-outer": "43%",
    "--dome-fade": "52%",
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
    { opacity: 1, duration: 3.2, ease: "power1.inOut" },
    "nameFade",
  );

  timeline.to(
    targets.navyBlob,
    {
      scale: 1.08,
      filter: "blur(18px)",
      duration: 3.6,
      ease: "power1.inOut",
    },
    "nameFade+=0.15",
  );

  timeline.to(
    document.documentElement,
    {
      "--dome-blue-bottom": "9%",
      "--dome-white-start": "12%",
      "--dome-white-end": "21%",
      "--dome-blue-top": "33%",
      "--dome-outer": "44%",
      "--dome-fade": "54%",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "nameFade",
  );

  return timeline;
}
