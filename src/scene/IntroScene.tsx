import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const nameRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const nameLayer = nameRef.current;

    if (!navyGlow || !navyBlob || !nameLayer) {
      return;
    }

    const timeline = createIntroTimeline({
      navyGlow,
      navyBlob,
      nameLayer,
    });

    return () => {
      timeline.kill();
    };
  }, []);

  return (
    <div className="intro">
      <NavyGlow ref={navyGlowRef} />
      <NameReveal nameRef={nameRef} />
      <div className="grain" aria-hidden />
      <div className="safari-bottom-fill" aria-hidden />
    </div>
  );
}
