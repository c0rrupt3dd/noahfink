import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import {
  createScrollReveal,
  refreshScrollReveal,
} from "../lib/scrollReveal";
import { initSmoothScroll, refreshSmoothScroll } from "../lib/smoothScroll";
import { HorizontalCards } from "./HorizontalCards";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const heroRef = useRef<HTMLElement>(null);
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);
  const horizontalTrackRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const hero = heroRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;
    const horizontalTrack = horizontalTrackRef.current;

    if (!hero || !navyGlow || !navyBlob || !nameStage || !horizontalTrack) {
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
      track: horizontalTrack,
      nameStage,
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
    <section className="hero" ref={heroRef}>
      <div className="intro">
        <NavyGlow ref={navyGlowRef} />
        <NameReveal stageRef={nameStageRef} />
        <div className="grain" aria-hidden />
      </div>
      <HorizontalCards trackRef={horizontalTrackRef} />
    </section>
  );
}
