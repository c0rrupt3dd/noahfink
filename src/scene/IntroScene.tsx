import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import {
  createHorizontalScroll,
  refreshHorizontalScroll,
} from "../lib/horizontalScroll";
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
  const horizontalSectionRef = useRef<HTMLElement>(null);
  const horizontalTrackRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const hero = heroRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;
    const horizontalSection = horizontalSectionRef.current;
    const horizontalTrack = horizontalTrackRef.current;

    if (
      !hero ||
      !navyGlow ||
      !navyBlob ||
      !nameStage ||
      !horizontalSection ||
      !horizontalTrack
    ) {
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

    const cleanupHorizontal = createHorizontalScroll({
      section: horizontalSection,
      track: horizontalTrack,
    });

    requestAnimationFrame(() => {
      refreshSmoothScroll();
      refreshScrollReveal();
      refreshHorizontalScroll();
    });

    return () => {
      introTimeline.kill();
      cleanupScroll();
      cleanupHorizontal();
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
      <HorizontalCards
        sectionRef={horizontalSectionRef}
        trackRef={horizontalTrackRef}
      />
    </>
  );
}
