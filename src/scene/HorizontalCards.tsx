import type { RefObject } from "react";
import { WireframeBuilding } from "./WireframeBuilding";

const cards = [
  {
    buildingId: "jkg",
    title: "Justinus-Kerner-Gymnasium Weinsberg",
    year: "2020-2024",
    subtitle: "Weinsberg",
    text: "Years 5 to 9.",
  },
  {
    buildingId: "ksoe",
    title: "Kaufmännische Schule Öhringen",
    year: "2024-2026",
    subtitle: "Commercial School, Öhringen",
    text: "Years 9 to 12.",
  },
  {
    buildingId: "rossall",
    title: "Rossall School",
    year: "2026-2028",
    subtitle: "Fleetwood",
    text: "Sixth Form. A Levels. Last two years.",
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
          {cards.map((card, index) => (
            <div className="horizontal-scroll__slide" key={card.title}>
              <article className="horizontal-scroll__card">
                <div className="horizontal-scroll__card-hud-top">
                  <span className="horizontal-scroll__card-dossier">
                    Dossier {String(index + 1).padStart(2, "0")}/03
                  </span>
                  <span className="horizontal-scroll__card-year">
                    {card.year}
                  </span>
                </div>
                <div className="horizontal-scroll__card-visual">
                  <WireframeBuilding buildingId={card.buildingId} />
                  <div
                    className="horizontal-scroll__card-scanlines"
                    aria-hidden
                  />
                </div>
                <div className="horizontal-scroll__card-info">
                  <h2 className="horizontal-scroll__card-title">
                    {card.title}
                  </h2>
                  <p className="horizontal-scroll__card-subtitle">
                    {card.subtitle}
                  </p>
                  <p className="horizontal-scroll__card-text">{card.text}</p>
                </div>
              </article>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
