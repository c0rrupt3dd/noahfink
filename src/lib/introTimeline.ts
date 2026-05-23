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
    filter: "blur(28px)",
  });
  gsap.set(document.documentElement, {
    "--dome-blue-bottom": "9%",
    "--dome-white-start": "15%",
    "--dome-white-end": "20%",
    "--dome-blue-top": "27%",
    "--dome-fade": "38%",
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
      scale: 1.04,
      filter: "blur(16px)",
      duration: 3.6,
      ease: "power1.inOut",
    },
    "nameFade+=0.15",
  );

  timeline.to(
    document.documentElement,
    {
      "--dome-blue-bottom": "10%",
      "--dome-white-start": "16%",
      "--dome-white-end": "21%",
      "--dome-blue-top": "28%",
      "--dome-fade": "40%",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "nameFade",
  );

  return timeline;
}
