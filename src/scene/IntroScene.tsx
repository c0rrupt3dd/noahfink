import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import {
  createScrollReveal,
  refreshScrollReveal,
} from "../lib/scrollReveal";
import { initSmoothScroll, refreshSmoothScroll } from "../lib/smoothScroll";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";
import { ScrollCinema } from "./ScrollCinema";

export function IntroScene() {
  const heroRef = useRef<HTMLElement>(null);
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const hero = heroRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;

    if (!hero || !navyGlow || !navyBlob || !nameStage) {
      return;
    }

    const cleanupSmoother = initSmoothScroll();

    const introTimeline = createIntroTimeline({
      nameLayer: nameStage,
      navyGlow,
      navyBlob,
    });

    const cleanupScroll = createScrollReveal({
      hero,
      navyGlow,
    });

    requestAnimationFrame(() => {
      refreshSmoothScroll();
      refreshScrollReveal();
    });

    return () => {
      introTimeline.kill();
      cleanupScroll();
      cleanupSmoother();
    };
  }, []);

  return (
    <>
      <section className="hero" ref={heroRef}>
        <div className="intro">
          <NavyGlow ref={navyGlowRef} />
          <NameReveal stageRef={nameStageRef} />
          <div className="grain" aria-hidden />
        </div>
      </section>
      <ScrollCinema />
      <div className="section-tail" aria-hidden />
    </>
  );
}
