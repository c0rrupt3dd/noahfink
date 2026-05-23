import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const baseRef = useRef<HTMLSpanElement>(null);
  const garamondRef = useRef<HTMLSpanElement>(null);
  const italianaRef = useRef<HTMLSpanElement>(null);
  const monoRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const baseLayer = baseRef.current;
    const garamondLayer = garamondRef.current;
    const italianaLayer = italianaRef.current;
    const monoLayer = monoRef.current;

    if (
      !navyGlow ||
      !navyBlob ||
      !baseLayer ||
      !garamondLayer ||
      !italianaLayer ||
      !monoLayer
    ) {
      return;
    }

    const timeline = createIntroTimeline({
      navyGlow,
      navyBlob,
      baseLayer,
      garamondLayer,
      italianaLayer,
      monoLayer,
    });

    return () => {
      timeline.kill();
    };
  }, []);

  return (
    <div className="intro">
      <NavyGlow ref={navyGlowRef} />
      <NameReveal
        layerRefs={{
          base: baseRef,
          garamond: garamondRef,
          italiana: italianaRef,
          mono: monoRef,
        }}
      />
      <div className="grain" aria-hidden />
    </div>
  );
}
