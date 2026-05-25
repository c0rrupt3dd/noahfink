import type { RefObject } from "react";

const cards = [
  {
    title: "Justinus-Kerner-Gymnasium Weinsberg",
    year: "2020-2024",
    subtitle: "Weinsberg",
    text: "Years 5 through 9 — my Gymnasium years in Weinsberg, where secondary school started for me.",
  },
  {
    title: "Kaufmännische Schule Öhringen",
    year: "2024-2026",
    subtitle: "Commercial School, Öhringen",
    text: "Years 9 through 12 — commercial school in Öhringen, a different rhythm and focus before boarding school.",
  },
  {
    title: "Rossall School",
    year: "2026-2028",
    subtitle: "Fleetwood",
    text: "My last two years at this UK boarding school, in Sixth Form, studying for my A Levels away from home.",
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
                <span className="horizontal-scroll__card-year">{card.year}</span>
                <h2 className="horizontal-scroll__card-title">{card.title}</h2>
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
