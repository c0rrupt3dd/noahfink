const NAME_BEFORE = "N";
const NAME_AFTER = "ah Fink";

interface NameRevealProps {
  stageRef: React.RefObject<HTMLDivElement | null>;
  oRef: React.RefObject<HTMLSpanElement | null>;
}

export function NameReveal({ stageRef, oRef }: NameRevealProps) {
  return (
    <div className="name-reveal">
      <div ref={stageRef} className="name-reveal__stage">
        <h1 className="name-reveal__title">
          {NAME_BEFORE}
          <span ref={oRef} className="name-reveal__o">
            o
          </span>
          {NAME_AFTER}
        </h1>
      </div>
    </div>
  );
}
