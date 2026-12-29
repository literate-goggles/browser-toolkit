"use client";

import { memo, useEffect, useState } from "react";
import { renderMathMarkdown } from "@/lib/math-markdown.mjs";
import { useOffline } from "./DailyAppControls";

import { paperPage } from "@/lib/reader.mjs";
import StudyVisual from "./StudyVisual";

const current = [
  ["tldr", "TL;DR"], ["novelty", "What's new?"], ["method", "How does it work?"],
  ["result", "Does it actually work?"], ["whyItMatters", "Why should I care?"],
];
const ratings = ["", "Worth knowing", "Interesting · summary sufficient", "Must read the original"];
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

function Finale({ finale }) {
  return <div className="daily-finale">
    <h3>2026 in Reinforcement Learning — What Have We Learned?</h3>
    {Object.entries({
      discoveries: "Ten discoveries", assumptions: "Assumptions challenged",
      questions: "Open questions", study: "Ten papers to study in depth",
      projects: "Three experiments to try", predictions: "Predictions for 2027",
    }).map(([field, title]) => <div key={field}>
      <h4>{title}</h4>
      <ol>{finale[field].map((row, i) => <li key={i}>
        {field === "study" ? <a href={"https://arxiv.org/abs/" + row.id}>{row.title}</a> : row}
      </li>)}</ol>
    </div>)}
  </div>;
}

const Review = memo(function Review({ item }) {
  const values = item.review || item;
  return (
    <>
      <div className="daily-research-meta">
        {item.importance && <span className="daily-stars">{"★".repeat(item.importance)} {ratings[item.importance]}</span>}
        {item.field && <span>{item.field}</span>}
        {item.source && <span>{item.source}{item.version > 0 && " · v" + item.version}</span>}
        {item.authors && <span>{item.featured ? "Featured" : "Brief"} · {item.authors} · {item.date}</span>}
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
        {(item.importance ? current : item.review ? sections : legacy).filter(([field]) => values[field]).map(([field, label]) => (
          <div key={field} className={field === "whyItMatters" ? "daily-research-why" : ""}>
            <strong>{label}</strong>
            <div className="math-text" dangerouslySetInnerHTML={{ __html: renderMathMarkdown(values[field]) }} />
            {field === "method" && item.methodVisual && <StudyVisual visual={item.methodVisual} />}
            {field === item.visualSection && <StudyVisual visual={item.visual} figure={item.figure} />}
          </div>
        ))}
      </div>
    </>
  );
});

export default function DailyResearch({ items, intro, rewind, status }) {
  const offline = useOffline();
  const [votes, setVotes] = useState(null);
  const [pending, setPending] = useState(null);
  const [failed, setFailed] = useState(null);
  useEffect(() => {
    if (rewind || offline || !items.length) return;
    const controller = new AbortController();
    fetch(endpoint, { signal: controller.signal, cache: "no-store" })
      .then(response => response.ok ? response.json() : {})
      .then(setVotes)
      .catch(() => { if (!controller.signal.aborted) setVotes({}); });
    return () => controller.abort();
  }, [offline, items, rewind]);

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

  const id = rewind ? "rewind-heading" : "research-heading";
  const notice = status === "failed" ? "Research refresh failed." :
    status === "pending" ? "Research is still being prepared." : "";
  if (!items.length && !notice) return null;
  return (
    <section className="daily-section daily-research-section" aria-labelledby={id}>
      <div className="daily-section-heading"><h2 id={id}>{rewind ? "2026 Rewind" : "Research"}</h2></div>
      <div className="daily-research-list">
        {!items.length && <p>{notice}</p>}
        {items.map((item, index) => (
          <article id={paperPage(id, item.id)} className="daily-research-card" key={item.id} data-reader-label={(rewind ? "Rewind · " : "") + item.title}>
            <div className="daily-research-body">
              {rewind && <div className="daily-rewind-tag">2026 Rewind · Day {rewind.day} of 7 · {index + 1}/{items.length}</div>}
              {index === 0 && (intro || notice) && <header className="research-lead">
                {rewind && <h3>{rewind.title}</h3>}
                {notice && <p>{notice}</p>}
                {intro && <div dangerouslySetInnerHTML={{__html: renderMathMarkdown(intro)}} />}
              </header>}
              <Review item={item} />
              <div className="research-feedback">
                <a href={item.url} target="_blank" rel="noreferrer">Read the source ↗</a>
                {item.code && <a href={item.code} target="_blank" rel="noreferrer">Code or model ↗</a>}
                {!rewind && !offline && (
                  <div className="research-votes" role="group" aria-label="Reading preferences">
                    {[1, -1].map(value => {
                      const label = value === 1 ? "More like this" : "Less like this";
                      return (
                        <button type="button" key={value} aria-pressed={votes?.[item.id] === value}
                          aria-label={label} title={label} disabled={!votes || Boolean(pending)}
                          onClick={() => rate(item.id, value)}>
                          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                            strokeWidth="1.7" strokeLinejoin="round" aria-hidden="true">
                            <path transform={value === -1 ? "rotate(180 12 12)" : undefined}
                              d="M7 10H3v11h4zm0 0 5-8h1a2 2 0 0 1 2 2l-1 5h5a2 2 0 0 1 2 2.4l-1.6 8a2 2 0 0 1-2 1.6H7" />
                          </svg>
                          <span>{label}</span>
                        </button>
                      );
                    })}
                  </div>
                )}
                {failed === item.id && <span role="alert">Couldn't save your preference. Try again.</span>}
              </div>
              {rewind && index === items.length - 1 && <div className="research-lead">
                <h3>Connecting the papers</h3>
                <p>{rewind.synthesis}</p>
                <p><strong>{rewind.question}</strong></p>
                {rewind.finale && <Finale finale={rewind.finale} />}
              </div>}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
