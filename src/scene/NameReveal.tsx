const NAME = "Noah Fink";

interface NameRevealProps {
  layerRefs: {
    base: React.RefObject<HTMLSpanElement | null>;
    garamond: React.RefObject<HTMLSpanElement | null>;
    italiana: React.RefObject<HTMLSpanElement | null>;
    mono: React.RefObject<HTMLSpanElement | null>;
  };
}

export function NameReveal({ layerRefs }: NameRevealProps) {
  return (
    <div className="name-reveal">
      <div className="name-reveal__stack">
        <span
          ref={layerRefs.base}
          className="name-reveal__layer name-reveal__layer--base"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.garamond}
          className="name-reveal__layer name-reveal__layer--garamond"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.italiana}
          className="name-reveal__layer name-reveal__layer--italiana"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.mono}
          className="name-reveal__layer name-reveal__layer--mono"
        >
          {NAME}
        </span>
      </div>
    </div>
  );
}
