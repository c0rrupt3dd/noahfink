import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import {
  createScrollExperience,
  refreshScrollExperience,
} from "../lib/scrollExperience";
import { initSmoothScroll, refreshSmoothScroll } from "../lib/smoothScroll";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";
import { ScrollCinema, type ScrollCinemaHandle } from "./ScrollCinema";

export function IntroScene() {
  const heroRef = useRef<HTMLElement>(null);
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);
  const cinemaRef = useRef<ScrollCinemaHandle>(null);

  useEffect(() => {
    const hero = heroRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;
    const cinema = cinemaRef.current;

    if (
      !hero ||
      !navyGlow ||
      !navyBlob ||
      !nameStage ||
      !cinema?.section ||
      !cinema.trace ||
      cinema.fragments.length === 0
    ) {
      return;
    }

    const cleanupSmoother = initSmoothScroll();

    const introTimeline = createIntroTimeline({
      nameLayer: nameStage,
      navyGlow,
      navyBlob,
    });

    const cleanupScroll = createScrollExperience({
      hero,
      cinema: cinema.section,
      nameStage,
      navyGlow,
      navyBlob,
      fragments: cinema.fragments,
      trace: cinema.trace,
    });

    requestAnimationFrame(() => {
      refreshSmoothScroll();
      refreshScrollExperience();
    });

    return () => {
      introTimeline.kill();
      cleanupScroll();
      cleanupSmoother();
    };
  }, []);

  return (
    <>
      <div className="atmosphere" aria-hidden>
        <NavyGlow ref={navyGlowRef} />
      </div>
      <section className="hero" ref={heroRef}>
        <div className="intro">
          <NameReveal stageRef={nameStageRef} />
          <div className="grain" aria-hidden />
        </div>
      </section>
      <ScrollCinema ref={cinemaRef} />
      <div className="section-tail" aria-hidden />
    </>
  );
}
