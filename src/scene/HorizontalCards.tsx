import type { RefObject } from "react";

const cards = [
  "Dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
  "Quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit.",
  "Occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
  "Ipsum primis in faucibus orci luctus et ultrices posuere cubilia curae; Donec velit neque, auctor sit amet aliquam vel.",
  "Turpis et commodo pharetra, est eros bibendum elit, nec luctus magna felis sollicitudin mauris.",
];

export function HorizontalCards({
  sectionRef,
  trackRef,
}: {
  sectionRef: RefObject<HTMLElement | null>;
  trackRef: RefObject<HTMLDivElement | null>;
}) {
  return (
    <section className="horizontal-scroll" ref={sectionRef}>
      <div className="horizontal-scroll__viewport">
        <div className="horizontal-scroll__track" ref={trackRef}>
          {cards.map((body, index) => (
            <article className="horizontal-scroll__card" key={index}>
              <p className="horizontal-scroll__card-body">{body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
