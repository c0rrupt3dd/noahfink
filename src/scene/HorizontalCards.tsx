import type { RefObject } from "react";

const cards = [
  {
    title: "Lorem ipsum",
    year: "2010-2012",
    subtitle: "Dolor sit amet",
    text: "Consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
  },
  {
    title: "Ut enim ad minim",
    year: "2014-2016",
    subtitle: "Quis nostrud exercitation",
    text: "Ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit.",
  },
  {
    title: "Excepteur sint",
    year: "2018-2020",
    subtitle: "Occaecat cupidatat",
    text: "Non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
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
                <div className="horizontal-scroll__card-heading">
                  <h2 className="horizontal-scroll__card-title">
                    <span className="horizontal-scroll__card-year">{card.year}</span>
                    {card.title}
                  </h2>
                </div>
                <p className="horizontal-scroll__card-subtitle">{card.subtitle}</p>
                <p className="horizontal-scroll__card-text">{card.text}</p>
              </article>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
