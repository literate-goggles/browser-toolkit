"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { levels } from "@/app/vocab/phrasebook/phrases";
import { speakText } from "@/lib/speech";
import FrenchGloss from "./FrenchGloss";
import DailyMathPractice from "./DailyMathPractice";
import DailyOpeningNames from "./DailyOpeningNames";
import DailyTimers from "./DailyTimers";
import DailyReader from "./DailyReader";
import DailyRiddles from "./DailyRiddles";

const phraseDeck = levels.flatMap(({ level, topics }) =>
  topics.flatMap(({ phrases }) =>
    phrases
      .filter(([text]) => /\s+\p{L}/u.test(text))
      .map(([word, correct, words]) => ({ word, correct, words, level }))
  )
);

function dailyFive(items, day) {
  if (day === null || !items.length) return [];
  return Array.from({ length: 5 }, (_, i) => items[(day * 5 + i) % items.length]);
}

function DailyFrench() {
  const [deck, setDeck] = useState([]);
  const [day, setDay] = useState(null);
  const [canListen, setCanListen] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    function updateDay() {
      setDay(Math.floor(Date.now() / 86400000));
    }
    updateDay();
    const interval = window.setInterval(updateDay, 60000);
    document.addEventListener("visibilitychange", updateDay);
    setCanListen("speechSynthesis" in window && "SpeechSynthesisUtterance" in window);
    const controller = new AbortController();
    fetch("/vocab/vocab-fr-basic.json", { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Deck unavailable");
        return response.json();
      })
      .then(({ items }) => setDeck(items))
      .catch((error) => { if (error.name !== "AbortError") setFailed(true); });
    return () => {
      window.clearInterval(interval);
      document.removeEventListener("visibilitychange", updateDay);
      controller.abort();
    };
  }, []);

  return (
    <>
      <FrenchCards items={dailyFive(deck, day)} failed={failed} canListen={canListen} />
      <FrenchCards items={dailyFive(phraseDeck, day)} phrases canListen={canListen} />
    </>
  );
}

function FrenchListen({ text, children }) {
  return (
    <button
      type="button"
      className="daily-french-listen"
      aria-label={`${children}: ${text}`}
      onClick={() => speakText(text, { speechLang: "fr-FR", speechRate: 0.85 })}
    >
      {children}
    </button>
  );
}

function FrenchCards({ items, phrases, canListen, failed }) {
  const headingId = phrases ? "phrases-heading" : "practice-heading";
  const label = phrases ? "Phrase" : "Word";
  return (
    <section className="daily-section daily-french" aria-labelledby={headingId}>
      <SectionHeading
        eyebrow={phrases ? "Daily phrases" : "Daily vocabulary"}
        title={phrases ? "French A0–A2" : "French A1"}
        headingId={headingId}
      />
      {!phrases && items.length === 0 && <p role="status">{failed ? "Vocabulary unavailable." : "Loading today's words…"}</p>}
      <div className="daily-french-deck">
      {items.map((item, index) => (
        <article className="daily-french-card" key={item.word}>
          <span className="daily-french-position">
            {label} {index + 1} of {items.length}{item.level && ` · ${item.level}`}
          </span>
          <h3 lang="fr">{item.word}</h3>
          {item.pronunciation && <p className="daily-french-pronunciation">{item.pronunciation}</p>}
          {canListen && (
            <FrenchListen text={item.word}>{phrases ? "Listen" : "Hear word"}</FrenchListen>
          )}
          <details>
            <summary><span className="french-reveal">Show translation</span><span className="french-hide">Hide translation</span></summary>
            <p className="daily-french-translation" lang="ru">{item.correct}</p>
            {item.words && <FrenchGloss words={item.words} />}
            {item.examples?.[0] && (
              <>
                <p className="daily-french-example" lang="fr">{item.examples[0]}</p>
                {item.exampleTranslations?.[0] && (
                  <p className="daily-french-example-ru" lang="ru">{item.exampleTranslations[0]}</p>
                )}
                {canListen && <FrenchListen text={item.examples[0]}>Hear example</FrenchListen>}
              </>
            )}
          </details>
        </article>
      ))}
      </div>
      <div className="daily-french-links">
        <a className="daily-french-link" href="/french-reader/">Read Harry Potter in French →</a>
        <Link className="daily-french-link" href={phrases ? "/vocab/phrasebook/" : "/vocab/"}>
          {phrases ? "Open the phrasebook" : "Open the vocabulary quiz"} <span aria-hidden="true">→</span>
        </Link>
      </div>
    </section>
  );
}

const HISTORY_LABELS = {
  event: "Event",
  holiday: "Holiday",
  birthday: "Born today",
};

const SAYING_GROUPS = [
  {
    language: "ru",
    label: "Russian",
    note: "Крылатые фразы и пословицы",
  },
  {
    language: "en",
    label: "English",
    note: "Catchphrases and proverbs",
  },
];

async function responseError(response) {
  try {
    const payload = await response.json();
    if (typeof payload?.detail === "string") return payload.detail;
  } catch {
    // Use the status fallback.
  }
  return `Request failed (${response.status})`;
}

function LoadingDashboard() {
  return (
    <div className="daily-loading" role="status" aria-live="polite">
      <div className="daily-loading-mark" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <div>
        <strong>Preparing today's brief</strong>
        <p>
          Reading history and ML sources, then selecting cars and poetry. The
          first daily refresh can take a little while.
        </p>
      </div>
    </div>
  );
}

function SectionHeading({ eyebrow, title, note, headingId }) {
  return (
    <div className="daily-section-heading">
      <div>
        <span>{eyebrow}</span>
        <h2 id={headingId}>{title}</h2>
      </div>
      {note && <p>{note}</p>}
    </div>
  );
}

function SourceLink({ href, children }) {
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
      <span aria-hidden="true">↗</span>
    </a>
  );
}

export default function DailyDashboard() {
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadDigest = useCallback(async () => {
    setError(null);
    try {
      const response = await fetch("/api/daily", { cache: "no-store" });
      if (!response.ok) throw new Error(await responseError(response));
      const next = await response.json();
      setPayload(next);
    } catch (loadError) {
      setError(loadError.message || "Could not load today's digest.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDigest();
    const interval = window.setInterval(() => void loadDigest(), 5 * 60 * 1000);
    return () => window.clearInterval(interval);
  }, [loadDigest]);

  const digest = payload?.digest;
  const generatedTime = digest
    ? new Intl.DateTimeFormat(undefined, {
        hour: "2-digit",
        minute: "2-digit",
        timeZoneName: "short",
      }).format(new Date(digest.generatedAt))
    : "";

  return (
    <DailyReader>
      <header className="daily-hero">
        <div className="daily-brand-row">
          <Link href="/" className="daily-brand">
            daily.chebakov.me
          </Link>
          <div className="daily-account-actions">
            {digest && (
              <span className="daily-generated">
                Updated {generatedTime}
                {payload.stale ? " (saved edition)" : ""}
              </span>
            )}
            <a href="/spending/" className="daily-sign-out">AI spending</a>
            <a href="/auth/logout" className="daily-sign-out">
              Sign out
            </a>
          </div>
        </div>
        <div className="daily-hero-copy">
          <span className="daily-kicker">Morning routine</span>
          <h1>A thoughtful start, prepared for you.</h1>
          <p>
            Practice French, revisit history, scan new machine learning work,
            keep a few good sayings, learn a car, and memorise a little Russian
            poetry.
          </p>
        </div>
        {digest && (
          <div className="daily-date-line">
            <time dateTime={digest.date}>{digest.displayDate}</time>
            <span>{digest.timezone}</span>
          </div>
        )}
        <div className="daily-reader-tip">
          Tap or click the edges to turn pages, or the center for the menu. Arrow keys work too.
        </div>
      </header>

      <DailyFrench />

      <DailyOpeningNames />

      <DailyRiddles />

      {loading && !digest && <LoadingDashboard />}

      {error && !digest && (
        <section className="daily-load-error" role="alert">
          <span>Daily research is temporarily unavailable.</span>
          <p>{error}</p>
          <button type="button" onClick={() => void loadDigest()}>
            Try again
          </button>
        </section>
      )}

      {payload?.warning && (
        <div className="daily-warning" role="status">
          {payload.warning}
        </div>
      )}

      {digest && (
        <>
          <section className="daily-section" aria-labelledby="history-heading">
            <SectionHeading
              eyebrow="Then and now"
              title="On this day"
              note="A bilingual selection from today's date pages."
              headingId="history-heading"
            />
            <div className="daily-history-grid">
              {digest.onThisDay.map((item, index) => (
                <article
                  className="daily-history-card"
                  key={`${item.language}-${item.category}-${item.title}-${index}`}
                  lang={item.language}
                >
                  <div className="daily-history-meta">
                    <span>{HISTORY_LABELS[item.category]}</span>
                    <span>{item.language.toUpperCase()}</span>
                  </div>
                  <div className="daily-history-year">
                    {item.year || "Today"}
                  </div>
                  <h3>{item.title}</h3>
                  <p>{item.detail}</p>
                  <SourceLink href={item.sourceUrl}>
                    {item.language === "ru"
                      ? "Russian Wikipedia"
                      : "English Wikipedia"}
                  </SourceLink>
                </article>
              ))}
            </div>
          </section>

          <section
            className="daily-section daily-sayings-section"
            aria-labelledby="sayings-heading"
          >
            <SectionHeading
              eyebrow="Words in circulation"
              title="Sayings worth keeping"
              note="Three Russian and three English proverbs sampled from the full source collections."
              headingId="sayings-heading"
            />
            <div className="daily-sayings-languages">
              {SAYING_GROUPS.map((group) => (
                <div
                  className="daily-sayings-language"
                  data-language={group.language}
                  key={group.language}
                  lang={group.language}
                >
                  <div className="daily-sayings-language-heading">
                    <span>{group.label}</span>
                    <p>{group.note}</p>
                  </div>
                  <div className="daily-sayings-list">
                    {(digest.sayings || [])
                      .filter((saying) => saying.language === group.language)
                      .map((saying, index) => (
                        <article className="daily-saying-card" key={saying.id}>
                          <span className="daily-saying-number">
                            {String(index + 1).padStart(2, "0")}
                          </span>
                          <blockquote>{saying.text}</blockquote>
                          {saying.translation && (
                            <div className="daily-saying-translation">
                              <strong>
                                {group.language === "ru"
                                  ? "English translation"
                                  : "Перевод на русский"}
                              </strong>
                              <span>{saying.translation}</span>
                            </div>
                          )}
                          <p>{saying.meaning}</p>
                          <div className="daily-saying-origin">
                            <strong>Origin / use</strong>
                            <span>{saying.origin}</span>
                          </div>
                          <SourceLink href={saying.sourceUrl}>
                            {saying.sourceLabel}
                          </SourceLink>
                        </article>
                      ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section
            className="daily-section daily-research-section"
            aria-labelledby="research-heading"
          >
            <SectionHeading
              eyebrow="Research radar"
              title="Machine learning"
              note="Selected for NLP, generative models, and image generation."
              headingId="research-heading"
            />
            <div className="daily-research-list">
              {digest.research.map((item, index) => (
                <article className="daily-research-card" key={item.id}>
                  <div className="daily-research-index">
                    {String(index + 1).padStart(2, "0")}
                  </div>
                  <div className="daily-research-body">
                    <div className="daily-research-meta">
                      <span>{item.field}</span>
                      <span>{item.source}</span>
                      {item.published && <span>{item.published}</span>}
                    </div>
                    <h3>{item.title}</h3>
                    <div className="daily-research-summary">
                      <div>
                        <strong>Problem</strong>
                        <p>{item.problem}</p>
                      </div>
                      <div>
                        <strong>Main idea</strong>
                        <p>{item.mainIdea}</p>
                      </div>
                      <div>
                        <strong>Result</strong>
                        <p>{item.result}</p>
                      </div>
                      <div className="daily-research-why">
                        <strong>Why it matters</strong>
                        <p>{item.whyItMatters}</p>
                      </div>
                    </div>
                    <SourceLink href={item.url}>Read the source</SourceLink>
                  </div>
                </article>
              ))}
            </div>
          </section>

          <DailyMathPractice />

          {digest.cars.length > 0 && (
          <section className="daily-section" aria-labelledby="cars-heading">
            <SectionHeading
              eyebrow="Automotive notebook"
              title="Cars worth knowing"
              note="Up to three models, with the context that made them important."
              headingId="cars-heading"
            />
            <div className="daily-car-grid">
              {digest.cars.map((car, index) => (
                <article className="daily-car-card" key={car.name}>
                  {car.imageUrl && (
                    <figure className="daily-car-image">
                      <a
                        href={car.imageSourceUrl || car.imageUrl}
                        target="_blank"
                        rel="noreferrer"
                        aria-label={`Open the image source for ${car.name}`}
                      >
                        <img
                          src={car.imageUrl}
                          onError={event => { event.currentTarget.closest("figure").hidden = true; }}
                          alt={car.imageAlt || `${car.name} car`}
                          loading="lazy"
                          decoding="async"
                        />
                      </a>
                      <figcaption>Image via Wikipedia</figcaption>
                    </figure>
                  )}
                  <span className="daily-car-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <div className="daily-car-meta">
                    <span>{car.years}</span>
                    <span>{car.country}</span>
                  </div>
                  <h3>{car.name}</h3>
                  <p className="daily-car-category">{car.category}</p>
                  <ul>
                    {car.notes.map((note) => (
                      <li key={note}>{note}</li>
                    ))}
                  </ul>
                  <div className="daily-car-why">
                    <strong>Why it matters</strong>
                    <p>{car.whyItMatters}</p>
                  </div>
                </article>
              ))}
            </div>
          </section>
          )}

          <section
            className="daily-section daily-poetry-section"
            aria-labelledby="poetry-heading"
          >
            <div className="daily-poetry-card">
              <div className="daily-poetry-intro">
                <span className="daily-kicker">Memory practice</span>
                <h2 id="poetry-heading">{digest.poem.title}</h2>
                <p>{digest.poem.author}</p>
                <div className="daily-poetry-note">
                  <strong>Memory cue</strong>
                  <span>{digest.poem.memoryNote}</span>
                </div>
              </div>
              <blockquote lang="ru">{digest.poem.text}</blockquote>
            </div>
          </section>

          <DailyTimers />

          <footer className="daily-footer" data-reader-label="Sources and more practice">
            <div>
              <span>Sources checked</span>
              <div className="daily-source-list">
                {digest.sources.map((source) => (
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noreferrer"
                    data-ok={source.ok}
                    key={source.label}
                  >
                    {source.label}
                  </a>
                ))}
              </div>
            </div>
            <Link href="/repeat-sentence/">More practice: Repeat Sentence</Link>
          </footer>
        </>
      )}
    </DailyReader>
  );
}
