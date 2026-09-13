const NAME = "Noah Fink";

interface NameRevealProps {
  stageRef: React.RefObject<HTMLDivElement | null>;
}

export function NameReveal({ stageRef }: NameRevealProps) {
  return (
    <div className="name-reveal">
      <div ref={stageRef} className="name-reveal__stage">
        <h1 className="name-reveal__title">{NAME}</h1>
      </div>
    </div>
  );
}
