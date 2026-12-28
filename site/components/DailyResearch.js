"use client";

import { memo, useEffect, useState } from "react";
import { renderMathMarkdown } from "@/lib/math-markdown.mjs";
import { useOffline } from "./DailyAppControls";

const sections = [
  ["tldr", "TL;DR"], ["whyItMatters", "Why I should care"],
  ["novelty", "Novelty"], ["method", "Method"], ["result", "Results"],
  ["assessment", "Critical assessment"], ["opportunities", "Research opportunities"],
  ["reproducibility", "Reproducibility"], ["recommendation", "Reading recommendation"],
];
const legacy = [
  ["problem", "Problem"], ["mainIdea", "Main idea"], ["result", "Result"],
  ["whyItMatters", "Why it matters"],
];
const endpoint = "/api/daily/research/feedback";

const Review = memo(function Review({ item }) {
  const values = item.review || item;
  return (
    <>
      <div className="daily-research-meta">
        <span>{item.field}</span>
        <span>{item.source}{item.version > 0 && " · v" + item.version}</span>
        {item.published && <span>{item.published}</span>}
        {item.strategy && <span>{item.strategy}</span>}
        {item.evidence && <span>{item.evidence}</span>}
      </div>
      <h3 dangerouslySetInnerHTML={{ __html: renderMathMarkdown(item.title, true) }} />
      <div className="daily-research-summary">
        {item.update && <div>
          <strong>What changed</strong>
          <p>{item.update}</p>
          {item.related.map(id =>
            <a key={id} href={"https://arxiv.org/abs/" + id}>Revisit {id} ↗ </a>)}
        </div>}
        {(item.review ? sections : legacy).map(([field, label]) => (
          <div key={field} className={field === "whyItMatters" ? "daily-research-why" : ""}>
            <strong>{label}</strong>
            <div className="math-text" dangerouslySetInnerHTML={{ __html: renderMathMarkdown(values[field]) }} />
          </div>
        ))}
      </div>
    </>
  );
});

export default function DailyResearch({ items }) {
  const offline = useOffline();
  const [votes, setVotes] = useState(null);
  const [pending, setPending] = useState(null);
  const [failed, setFailed] = useState(null);
  useEffect(() => {
    if (offline || !items.length) return;
    const controller = new AbortController();
    fetch(endpoint, { signal: controller.signal, cache: "no-store" })
      .then(response => response.ok ? response.json() : {})
      .then(setVotes)
      .catch(() => { if (!controller.signal.aborted) setVotes({}); });
    return () => controller.abort();
  }, [offline, items]);

  async function rate(id, value) {
    const rating = votes[id] === value ? 0 : value;
    setPending(id);
    setFailed(null);
    try {
      const result = await fetch(endpoint, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, rating }), redirect: "error",
      });
      if (!result.ok) throw Error();
      setVotes(current => ({ ...current, [id]: rating }));
    } catch {
      setFailed(id);
    } finally {
      setPending(null);
    }
  }

  if (!items.length) return null;
  return (
    <section className="daily-section daily-research-section" aria-labelledby="research-heading">
      <div className="daily-section-heading"><h2 id="research-heading">Research</h2></div>
      <div className="daily-research-list">
        {items.map(item => (
          <article className="daily-research-card" key={item.id} data-reader-label={item.title}>
            <div className="daily-research-body">
              <Review item={item} />
              <div className="research-feedback">
                <a href={item.url} target="_blank" rel="noreferrer">Read the source ↗</a>
                {!offline && [1, -1].map(value => (
                  <button type="button" key={value} aria-pressed={votes?.[item.id] === value}
                    disabled={!votes || Boolean(pending)} onClick={() => rate(item.id, value)}>
                    {value === 1 ? "More like this" : "Less like this"}
                  </button>
                ))}
                {failed === item.id && <span role="alert">Couldn't save your preference. Try again.</span>}
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
