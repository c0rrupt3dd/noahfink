import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import { createScrollReveal } from "../lib/scrollReveal";
import { DayJourney } from "./DayJourney";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const heroRef = useRef<HTMLElement>(null);
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const hero = heroRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;
    if (!hero || !navyGlow || !navyBlob || !nameStage) return;

    const introTimeline = createIntroTimeline({ nameLayer: nameStage, navyGlow, navyBlob });
    const cleanupScroll = createScrollReveal({ hero, navyGlow });

    return () => {
      introTimeline.kill();
      cleanupScroll();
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
      <DayJourney />
    </>
  );
}
