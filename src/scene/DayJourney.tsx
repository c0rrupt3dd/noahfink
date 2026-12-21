import { useEffect, useRef } from "react";
import { chapters, closing } from "../data/chapters";
import { createDayStage } from "../lib/dayStage";

export function DayJourney() {
  const sectionRef = useRef<HTMLElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const closingRef = useRef<HTMLDivElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const turnRef = useRef<HTMLParagraphElement>(null);
  const lampsRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    const section = sectionRef.current;
    const stage = stageRef.current;
    const title = titleRef.current;
    const [turn, lamps] = [turnRef.current, lampsRef.current];
    if (!section || !stage || !title || !turn || !lamps) return;
    return createDayStage({
      section,
      stage,
      captions: [...stage.querySelectorAll<HTMLElement>(".day__caption")],
      closing: closingRef.current,
      title,
      hints: { turn, lamps },
    });
  }, []);

  return (
    <section className="day" ref={sectionRef}>
      <div className="day__stage" ref={stageRef}>
        <h1 className="day__title" ref={titleRef}>Noah Fink</h1>
        {chapters.map(({ id, place, school, years }) => (
          <div className="day__caption" key={id}>
            <h2 className="day__place">{place}</h2>
            <p className="day__detail">
              {school}
              <br />
              {years}
            </p>
          </div>
        ))}
        <p className="day__hint" ref={turnRef}>Drag to turn the school</p>
        <p className="day__hint" ref={lampsRef}>Touch the windows to switch on the lights</p>
        <div className="day__closing" ref={closingRef}>
          {closing.line && <p className="day__line">{closing.line}</p>}
          {closing.email && <a className="day__detail" href={`mailto:${closing.email}`}>{closing.email}</a>}
          <a className="day__credit" href={`${import.meta.env.BASE_URL}models/credits.md`}>
            Building data © LGL Baden-Württemberg, OpenStreetMap contributors, Environment Agency
          </a>
        </div>
      </div>
    </section>
  );
}
