"use client";

import { useEffect, useState } from "react";
import styles from "./DailyRiddles.module.css";

const ruLevels = { "warm-up": "Разминка", core: "На смекалку", stretch: "Вызов" };

function Riddle({ item, number }) {
  const ru = item.language === "ru";
  const label = ru ? "Загадка" : "Riddle";
  return (
    <article
      className={`daily-riddle ${styles.card}`}
      id={`riddle-${item.language}-${number}`}
      lang={item.language}
      data-reader-label={`${label} ${number} · ${item.question.slice(0, 46)}`}
    >
      <div className={styles.meta}>
        <span>{label} {number} / 3</span>
        <span>{ru ? ruLevels[item.difficulty] : item.difficulty}</span>
      </div>
      <h3>{item.question}</h3>
      <div className={styles.reveal}>
        <details>
          <summary>{ru ? "Подсказка" : "Hint"}</summary>
          <p>{item.hint}</p>
        </details>
        <details>
          <summary>{ru ? "Ответ" : "Answer"}</summary>
          <strong>{item.answer}</strong>
          <p>{item.explanation}</p>
        </details>
      </div>
      <footer>{item.source} · {item.ref}</footer>
    </article>
  );
}

export default function DailyRiddles() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      if (document.hidden) return;
      try {
        const response = await fetch("/api/daily/riddles", {
          signal: controller.signal, cache: "no-store",
        });
        if (!response.ok) throw new Error();
        const next = await response.json();
        if (!Array.isArray(next.items) || next.items.length !== 6) throw new Error();
        setData(next);
        setFailed(false);
      } catch {
        if (!controller.signal.aborted) setFailed(true);
      }
    }
    void load();
    const timer = window.setInterval(load, 300000);
    document.addEventListener("visibilitychange", load);
    return () => {
      controller.abort();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", load);
    };
  }, [attempt]);

  return (
    <section className={`daily-section ${styles.section}`} aria-labelledby="riddles-heading">
      <div className="daily-section-heading">
        <div><span>Wordplay and logic</span><h2 id="riddles-heading">Daily riddles</h2></div>
        <p>Three in Russian, three in English. Open a hint if you get stuck.</p>
      </div>
      {failed && <p role="alert">
        {data ? "Showing the last loaded riddles." : "Couldn't load riddles."}{" "}
        <button type="button" onClick={() => setAttempt(a => a + 1)}>Retry</button>
      </p>}
      {!data && !failed && <p role="status">Loading riddles…</p>}
      <div className={styles.grid}>
        {data?.items.map((item, index) => (
          <Riddle key={data.date + "-" + item.id} item={item} number={index % 3 + 1} />
        ))}
      </div>
    </section>
  );
}
