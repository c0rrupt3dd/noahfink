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
    "--dome-white": "6.5%",
    "--dome-mid": "11%",
    "--dome-navy-start": "16%",
    "--dome-navy-end": "23%",
    "--dome-fade": "29%",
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
      "--dome-white": "7.5%",
      "--dome-mid": "12.5%",
      "--dome-navy-start": "17.5%",
      "--dome-navy-end": "24.5%",
      "--dome-fade": "31%",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "nameFade",
  );

  return timeline;
}
