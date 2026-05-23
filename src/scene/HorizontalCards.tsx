import type { RefObject } from "react";

const cards = [
  {
    title: "Lorem ipsum",
    body: "Dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
  },
  {
    title: "Ut enim ad minim",
    body: "Quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit.",
  },
  {
    title: "Excepteur sint",
    body: "Occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
  },
  {
    title: "Vestibulum ante",
    body: "Ipsum primis in faucibus orci luctus et ultrices posuere cubilia curae; Donec velit neque, auctor sit amet aliquam vel.",
  },
  {
    title: "Pellentesque in",
    body: "Turpis et commodo pharetra, est eros bibendum elit, nec luctus magna felis sollicitudin mauris.",
  },
];

export function HorizontalCards({
  sectionRef,
  trackRef,
  viewportRef,
}: {
  sectionRef: RefObject<HTMLElement | null>;
  trackRef: RefObject<HTMLDivElement | null>;
  viewportRef: RefObject<HTMLDivElement | null>;
}) {
  return (
    <section className="horizontal-scroll" ref={sectionRef}>
      <div className="horizontal-scroll__viewport" ref={viewportRef}>
        <div className="horizontal-scroll__track" ref={trackRef}>
          {cards.map((card) => (
            <div className="horizontal-scroll__slide" key={card.title}>
              <article className="horizontal-scroll__card">
                <h2 className="horizontal-scroll__card-title">{card.title}</h2>
                <p className="horizontal-scroll__card-body">{card.body}</p>
              </article>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
