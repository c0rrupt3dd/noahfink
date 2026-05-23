import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import {
  createScrollParallax,
  refreshScrollParallax,
} from "../lib/scrollParallax";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const scrollRef = useRef<HTMLElement>(null);
  const introRef = useRef<HTMLDivElement>(null);
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameStageRef = useRef<HTMLDivElement>(null);
  const oRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const scrollScene = scrollRef.current;
    const intro = introRef.current;
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameStage = nameStageRef.current;
    const oLetter = oRef.current;

    if (
      !scrollScene ||
      !intro ||
      !navyGlow ||
      !navyBlob ||
      !nameStage ||
      !oLetter
    ) {
      return;
    }

    const introTimeline = createIntroTimeline({
      nameLayer: nameStage,
      navyGlow,
      navyBlob,
    });

    const cleanupScroll = createScrollParallax({
      scrollScene,
      intro,
      nameStage,
      oLetter,
      navyGlow,
      navyBlob,
    });

    requestAnimationFrame(() => {
      refreshScrollParallax();
    });

    return () => {
      introTimeline.kill();
      cleanupScroll();
    };
  }, []);

  return (
    <section className="scroll-scene" ref={scrollRef}>
      <div className="intro" ref={introRef}>
        <NavyGlow ref={navyGlowRef} />
        <NameReveal stageRef={nameStageRef} oRef={oRef} />
        <div className="grain" aria-hidden />
      </div>
    </section>
  );
}
