const NAME = "Noah Fink";

interface NameRevealProps {
  nameRef: React.RefObject<HTMLHeadingElement | null>;
}

export function NameReveal({ nameRef }: NameRevealProps) {
  return (
    <div className="name-reveal">
      <h1 ref={nameRef} className="name-reveal__title">
        {NAME}
      </h1>
    </div>
  );
}
