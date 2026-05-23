import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface ScrollParallaxTargets {
  scrollScene: HTMLElement;
  intro: HTMLElement;
  nameStage: HTMLElement;
  oLetter: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
}

function setOriginOnO(
  nameStage: HTMLElement,
  oLetter: HTMLElement,
) {
  const stageRect = nameStage.getBoundingClientRect();
  const oRect = oLetter.getBoundingClientRect();
  const x = oRect.left + oRect.width / 2 - stageRect.left;
  const y = oRect.top + oRect.height / 2 - stageRect.top;
  gsap.set(nameStage, { transformOrigin: `${x}px ${y}px` });
}

export function createScrollParallax(targets: ScrollParallaxTargets) {
  setOriginOnO(targets.nameStage, targets.oLetter);

  const onResize = () => {
    setOriginOnO(targets.nameStage, targets.oLetter);
    ScrollTrigger.refresh();
  };

  window.addEventListener("resize", onResize);

  gsap.set(targets.nameStage, { scale: 1, x: "-1.2%", y: "-0.8%" });

  const pin = ScrollTrigger.create({
    trigger: targets.scrollScene,
    start: "top top",
    end: "+=340%",
    pin: targets.intro,
    pinSpacing: true,
    anticipatePin: 1,
  });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.scrollScene,
      start: "top top",
      end: "+=340%",
      scrub: 1.1,
    },
  });

  timeline.to(
    targets.nameStage,
    {
      scale: 56,
      ease: "power1.in",
    },
    0,
  );

  timeline.to(
    targets.nameStage,
    {
      opacity: 0,
      ease: "power2.in",
    },
    0.62,
  );

  timeline.to(
    targets.navyGlow,
    {
      yPercent: -18,
      opacity: 0.3,
      ease: "none",
    },
    0,
  );

  timeline.to(
    targets.navyBlob,
    {
      scale: 1.28,
      yPercent: -12,
      ease: "none",
    },
    0,
  );

  return () => {
    pin.kill();
    timeline.scrollTrigger?.kill();
    timeline.kill();
    window.removeEventListener("resize", onResize);
  };
}

export function refreshScrollParallax() {
  ScrollTrigger.refresh();
}
