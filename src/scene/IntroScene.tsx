import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import { HorizontalCards } from "./HorizontalCards";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);
  const horizontalSectionRef = useRef<HTMLElement>(null);
  const horizontalViewportRef = useRef<HTMLDivElement>(null);
  const horizontalTrackRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameLayer = nameStageRef.current;
    if (!navyGlow || !navyBlob || !nameLayer ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timeline = createIntroTimeline({ nameLayer, navyGlow, navyBlob });
    return () => { timeline.kill(); };
  }, []);

  return (
    <main>
      <section className="hero">
        <div className="intro">
          <NavyGlow ref={navyGlowRef} />
          <NameReveal stageRef={nameStageRef} />
          <a className="journey-link" href="#journey">A little of my story <span aria-hidden="true">↓</span></a>
          <div className="grain" aria-hidden />
        </div>
      </section>
      <HorizontalCards
        sectionRef={horizontalSectionRef}
        viewportRef={horizontalViewportRef}
        trackRef={horizontalTrackRef}
      />
    </main>
  );
}
