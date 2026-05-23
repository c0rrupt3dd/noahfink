const NAME = "Noah Fink";

interface NameRevealProps {
  layerRefs: {
    sfPro: React.RefObject<HTMLSpanElement | null>;
    inter: React.RefObject<HTMLSpanElement | null>;
    cursive: React.RefObject<HTMLSpanElement | null>;
    times: React.RefObject<HTMLSpanElement | null>;
  };
}

export function NameReveal({ layerRefs }: NameRevealProps) {
  return (
    <div className="name-reveal">
      <div className="name-reveal__stack">
        <span
          ref={layerRefs.sfPro}
          className="name-reveal__layer name-reveal__layer--sf-pro"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.inter}
          className="name-reveal__layer name-reveal__layer--inter"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.cursive}
          className="name-reveal__layer name-reveal__layer--cursive"
        >
          {NAME}
        </span>
        <span
          ref={layerRefs.times}
          className="name-reveal__layer name-reveal__layer--times"
        >
          {NAME}
        </span>
      </div>
    </div>
  );
}
