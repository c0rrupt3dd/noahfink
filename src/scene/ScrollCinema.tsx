import { useEffect, useRef } from "react";
import { createScrollCinema, refreshScrollCinema } from "../lib/scrollCinema";

const FRAGMENTS = ["motion", "systems", "finklabs"];

export function ScrollCinema() {
  const sectionRef = useRef<HTMLElement>(null);
  const horizonRef = useRef<HTMLDivElement>(null);
  const horizonGlowRef = useRef<HTMLDivElement>(null);
  const fragmentRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const traceRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const section = sectionRef.current;
    const horizon = horizonRef.current;
    const horizonGlow = horizonGlowRef.current;
    const trace = traceRef.current;
    const fragments = fragmentRefs.current.filter(
      (fragment): fragment is HTMLSpanElement => fragment !== null,
    );

    if (!section || !horizon || !horizonGlow || !trace || fragments.length === 0) {
      return;
    }

    const cleanup = createScrollCinema({
      section,
      horizon,
      horizonGlow,
      fragments,
      trace,
    });

    requestAnimationFrame(() => {
      refreshScrollCinema();
    });

    return cleanup;
  }, []);

  return (
    <section className="section-cinema" ref={sectionRef}>
      <div className="cinema-stage">
        <div className="cinema-horizon" ref={horizonRef} aria-hidden>
          <div className="cinema-horizon__glow" ref={horizonGlowRef} />
        </div>
        <div className="cinema-fragments" aria-hidden>
          {FRAGMENTS.map((word, index) => (
            <span
              key={word}
              ref={(element) => {
                fragmentRefs.current[index] = element;
              }}
              className={`cinema-fragment cinema-fragment--${index + 1}`}
            >
              {word}
            </span>
          ))}
          <span ref={traceRef} className="cinema-fragment cinema-fragment--trace">
            signal
          </span>
        </div>
        <div className="grain" aria-hidden />
      </div>
    </section>
  );
}
