import { useEffect, useRef } from "react";
import { createIntroTimeline } from "../lib/introTimeline";
import { NameReveal } from "./NameReveal";
import { NavyGlow } from "./NavyGlow";

export function IntroScene() {
  const navyGlowRef = useRef<HTMLDivElement>(null);
  const sfProRef = useRef<HTMLSpanElement>(null);
  const interRef = useRef<HTMLSpanElement>(null);
  const cursiveRef = useRef<HTMLSpanElement>(null);
  const timesRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const navyGlow = navyGlowRef.current;
    const navyBlob = navyGlow?.querySelector<HTMLElement>(".navy-glow__blob");
    const sfProLayer = sfProRef.current;
    const interLayer = interRef.current;
    const cursiveLayer = cursiveRef.current;
    const timesLayer = timesRef.current;

    if (
      !navyGlow ||
      !navyBlob ||
      !sfProLayer ||
      !interLayer ||
      !cursiveLayer ||
      !timesLayer
    ) {
      return;
    }

    const timeline = createIntroTimeline({
      navyGlow,
      navyBlob,
      sfProLayer,
      interLayer,
      cursiveLayer,
      timesLayer,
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
          sfPro: sfProRef,
          inter: interRef,
          cursive: cursiveRef,
          times: timesRef,
        }}
      />
      <div className="grain" aria-hidden />
    </div>
  );
}
