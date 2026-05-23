import { forwardRef, useImperativeHandle, useRef } from "react";

const FRAGMENTS = ["motion", "systems"];

export interface ScrollCinemaHandle {
  section: HTMLElement | null;
  fragments: HTMLElement[];
  trace: HTMLElement | null;
}

export const ScrollCinema = forwardRef<ScrollCinemaHandle>(function ScrollCinema(
  _,
  ref,
) {
  const sectionRef = useRef<HTMLElement>(null);
  const fragmentRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const traceRef = useRef<HTMLSpanElement>(null);

  useImperativeHandle(ref, () => ({
    get section() {
      return sectionRef.current;
    },
    get fragments() {
      return fragmentRefs.current.filter(
        (fragment): fragment is HTMLSpanElement => fragment !== null,
      );
    },
    get trace() {
      return traceRef.current;
    },
  }));

  return (
    <section className="section-cinema" ref={sectionRef}>
      <div className="cinema-stage">
        <div className="cinema-fragments" aria-hidden>
          <div className="cinema-fragments__line">
            {FRAGMENTS.map((word, index) => (
              <span
                key={word}
                ref={(element) => {
                  fragmentRefs.current[index] = element;
                }}
                className="cinema-fragment"
              >
                {word}
              </span>
            ))}
          </div>
          <span ref={traceRef} className="cinema-fragment cinema-fragment--trace">
            finklabs
          </span>
        </div>
      </div>
    </section>
  );
});
