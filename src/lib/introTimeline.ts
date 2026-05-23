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
    scale: 0.98,
    filter: "blur(34px)",
  });
  gsap.set(document.documentElement, {
    "--dome-white": "13%",
    "--dome-mid": "24%",
    "--dome-navy": "36%",
    "--dome-fade": "50%",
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
      "--dome-white": "15%",
      "--dome-mid": "28%",
      "--dome-navy": "40%",
      "--dome-fade": "54%",
      duration: 3.8,
      ease: "power1.inOut",
    },
    "nameFade",
  );

  timeline.to(targets.navyBlob, {
    scale: 1.06,
    duration: 5.5,
    ease: "sine.inOut",
    repeat: -1,
    yoyo: true,
  });

  timeline.to(
    document.documentElement,
    {
      "--dome-white": "16%",
      duration: 5.5,
      ease: "sine.inOut",
      repeat: -1,
      yoyo: true,
    },
    "<",
  );

  return timeline;
}
