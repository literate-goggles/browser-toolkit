"use client";

import katex from "katex";
import { useCallback, useEffect, useMemo, useState } from "react";

function MathText({ children }) {
  const parts = useMemo(
    () => String(children || "").split(/(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$)/g),
    [children]
  );

  return (
    <span className="math-text">
      {parts.map((part, index) => {
        const display = part.startsWith("$$") && part.endsWith("$$");
        const inline = !display && part.startsWith("$") && part.endsWith("$");
        if (!display && !inline) {
          return <span key={`${index}-${part.slice(0, 12)}`}>{part}</span>;
        }
        const source = part.slice(display ? 2 : 1, display ? -2 : -1);
        const rendered = katex.renderToString(source, {
          displayMode: display,
          throwOnError: false,
          strict: "warn",
          trust: false,
        });
        return (
          <span
            className={display ? "math-display" : "math-inline"}
            dangerouslySetInnerHTML={{ __html: rendered }}
            key={`${index}-${source.slice(0, 12)}`}
          />
        );
      })}
    </span>
  );
}

async function responseError(response) {
  try {
    const payload = await response.json();
    if (typeof payload?.detail === "string") return payload.detail;
  } catch {
    // Use the status fallback.
  }
  return `Request failed (${response.status})`;
}

function Solution({ steps, finalAnswer, pythonSolution }) {
  return (
    <div className="math-solution">
      <ol>
        {steps.map((step, index) => (
          <li key={`${step.label}-${index}`}>
            <strong>{step.label}</strong>
            <MathText>{step.explanation}</MathText>
          </li>
        ))}
      </ol>
      <div className="math-final-answer">
        <span className="math-final-label">Answer</span>
        <MathText>{finalAnswer}</MathText>
      </div>
      {pythonSolution && (
        <div className="math-python-solution">
          <div>
            <span>Python 3 solution</span>
            <span>Runnable reference</span>
          </div>
          <pre>
            <code>{pythonSolution}</code>
          </pre>
        </div>
      )}
    </div>
  );
}

function ProblemCard({ problem, index, onSolutionOpened, onSetAside, subject }) {
  const [saving, setSaving] = useState(false);
  async function setAside(action) {
    if (action === "broken" && !window.confirm("Set this card aside and exclude its catalog exercise from future draws?")) return;
    setSaving(true);
    try {
      await onSetAside(problem.id, action);
    } catch (error) {
      window.alert(error.message);
    } finally {
      setSaving(false);
    }
  }
  const [trackingState, setTrackingState] = useState("idle");
  const [trackingError, setTrackingError] = useState("");
  const solutionOpened = problem.solutionOpened || trackingState === "saved";

  const recordSolutionOpened = useCallback(async () => {
    if (solutionOpened || trackingState === "saving") return;
    setTrackingState("saving");
    setTrackingError("");
    try {
      await onSolutionOpened(problem.id);
      setTrackingState("saved");
    } catch (saveError) {
      setTrackingState("error");
      setTrackingError(
        saveError.message || "The solution view could not be saved."
      );
    }
  }, [onSolutionOpened, problem.id, solutionOpened, trackingState]);

  return (
    <article className="math-problem-card">
      <div className="math-problem-topline">
        <span className="practice-page-label">Problem {index + 1} · {subject}</span>
        <span
          className={`math-difficulty math-difficulty-${problem.difficulty}`}
        >
          {problem.difficulty}{problem.sourceDifficulty && " · " + problem.sourceDifficulty + "/5"}
        </span>
      </div>
      <h3>
        <MathText>{problem.title}</MathText>
      </h3>
      <a
        className="math-problem-source"
        href={problem.sourceUrl}
        target="_blank"
        rel="noreferrer"
      >
        {!problem.exerciseId ? "Legacy practice" : problem.sourceType === "case" ? "Adapted case" : "Book exercise"}
        <span>{problem.sourceTitle}</span>
        <span aria-hidden="true">↗</span>
      </a>
      {problem.exerciseId && (
        <div className="math-citation">
          {problem.sourceConnection}
        </div>
      )}
      <div className="math-concepts">
        {problem.concepts.map((concept) => (
          <span key={concept}>
            <MathText>{concept}</MathText>
          </span>
        ))}
      </div>
      <div className="math-statement">
        <MathText>{problem.statement}</MathText>
        {problem.illustration && <img className="math-illustration" src={problem.illustration} alt={"Illustration for " + problem.title} />}
      </div>

      {problem.disposition ? (
        <div role="status" className="math-citation">
          {problem.disposition === "broken" ? "Removed from future draws." : "Set aside for 14 days."}
          {" "}A replacement will be requested at the next refresh.
        </div>
      ) : <>
      <div
        className="math-solution-state"
        data-opened={solutionOpened}
        role="status"
      >
        <span aria-hidden="true" />
        <div>
          <strong>
            {solutionOpened
              ? "Solution opened"
              : trackingState === "saving"
                ? "Saving solution view"
                : "Solution not opened"}
          </strong>
          <p>
            {solutionOpened
              ? "Counted as solved; a new problem can replace it tomorrow."
              : trackingState === "error"
                ? trackingError
                : "Not counted as solved; this problem will remain eligible for tomorrow."}
          </p>
        </div>
        {trackingState === "error" && !solutionOpened && (
          <button type="button" onClick={() => void recordSolutionOpened()}>
            Retry
          </button>
        )}
      </div>

      <details className="math-disclosure math-hint">
        <summary>Show hint</summary>
        <div>
          <MathText>{problem.hint}</MathText>
        </div>
      </details>

      <details
        className="math-disclosure"
        onToggle={(event) => {
          if (event.currentTarget.open) void recordSolutionOpened();
        }}
      >
        <summary>Open worked solution</summary>
        <Solution
          steps={problem.solutionSteps}
          finalAnswer={problem.finalAnswer}
          pythonSolution={problem.pythonSolution}
        />
      </details>

      <div className="math-actions">
        {!solutionOpened && problem.exerciseId && (
          <button type="button" disabled={saving || trackingState === "saving"} onClick={() => setAside("skip")}>Skip 14 days</button>
        )}
        <button type="button" disabled={saving || trackingState === "saving"} onClick={() => setAside("broken")}>
          {problem.exerciseId ? "Report broken" : "Dismiss legacy card"}
        </button>
      </div>
      </>}
      {!problem.exerciseId && <p className="math-source-connection">
        <strong>Source connection</strong>
        <MathText>{problem.sourceConnection}</MathText>
      </p>}
    </article>
  );
}

export default function DailyMathPractice() {
  const [payload, setPayload] = useState(null);
  const [page, setPage] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setError("");
    try {
      const response = await fetch("/api/daily/math", { cache: "no-store" });
      if (!response.ok) throw new Error(await responseError(response));
      const next = await response.json();
      setPayload(next);
    } catch (loadError) {
      setError(loadError.message || "Could not load today's problem set.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const interval = window.setInterval(() => void load(), payload?.preparing ? 30_000 : 300_000);
    return () => window.clearInterval(interval);
  }, [load, payload?.preparing]);

  const subjects = payload?.digest?.subjects || [];
  const cards = subjects.flatMap(subject => subject.problems.map(problem => ({
    problem,
    language: problem.book === "sevastyanov" ? "ru" : subject.language,
    title: problem.book === "sevastyanov" ? "Probability" : subject.title,
  }))).sort((a,b) => a.problem.page - b.problem.page);
  const completed = cards.filter(({ problem }) => problem.solutionOpened).length;
  const coverage = Object.values(payload?.coverage || {});
  const total = coverage.reduce((sum, item) => sum + item.total, 0);
  const done = coverage.reduce((sum, item) => sum + item.completed, 0);
  const pace = payload?.dailyLimit || 20;
  const days = Math.ceil((total - done) / pace);
  const active = Math.min(page, cards.length);
  const setAside = useCallback(async (problemId, action) => {
    const response = await fetch(
      `/api/daily/math/problems/${encodeURIComponent(problemId)}/${action}`,
      { method: "POST", cache: "no-store" }
    );
    if (!response.ok) throw new Error(await responseError(response));
    await load();
  }, [load]);

  const recordSolutionOpened = useCallback(async (problemId) => {
    const response = await fetch(
      `/api/daily/math/problems/${encodeURIComponent(problemId)}/solution-opened`,
      {
        method: "POST",
        cache: "no-store",
        keepalive: true,
      }
    );
    if (!response.ok) throw new Error(await responseError(response));
    await load();
  }, [load]);

  return (
    <section
      className="daily-section daily-math-section"
      aria-labelledby="math-heading"
    >
      <div className="daily-section-heading">
        <div>
          <span>Daily problem studio</span>
          <h2 id="math-heading">Mathematics and ML practice</h2>
        </div>
        <p>{completed} of {cards.length} complete · One problem per page</p>
      </div>

      {loading && !payload && (
        <div className="math-loading" role="status" aria-live="polite">
          <span className="math-loading-orbit" aria-hidden="true" />
          <div>
            <strong>Preparing today's problem set</strong>
            <p>
              New problems are prepared in the background. Your saved set stays available until they are ready.
            </p>
          </div>
        </div>
      )}

      {error && !payload && (
        <div className="math-error" role="alert">
          <strong>Problem studio is temporarily unavailable.</strong>
          <p>{error}</p>
          <button type="button" onClick={() => void load()}>
            Try again
          </button>
        </div>
      )}

      {payload?.warning && (
        <div className="math-warning" role="status">
          {payload.warning}
        </div>
      )}

      {payload && <>
        <nav className="math-subject-tabs" aria-label="Problem pages">
          {cards.map(({problem}, index) => (
            <button type="button" key={problem.id} aria-current={index === active ? "page" : undefined}
              onClick={() => setPage(index)} aria-label={`Problem ${index + 1}: ${problem.title}`}>
              {index + 1}{problem.solutionOpened ? " ✓" : ""}
            </button>
          ))}
          <button type="button" aria-current={active === cards.length ? "page" : undefined}
            onClick={() => setPage(cards.length)}>Progress</button>
        </nav>
        {cards.map(({problem, language, title}, index) => (
          <div className="math-subject-panel" key={problem.id} lang={language}
            data-active={index === active} id={`math-page-${index + 1}`}
            data-reader-label={`Problem ${index + 1} · ${title}`}>
            <ProblemCard problem={problem} index={index} subject={title}
              onSetAside={setAside} onSolutionOpened={recordSolutionOpened} />
          </div>
        ))}
        <div className="math-subject-panel" data-active={active === cards.length}
          id="math-progress" data-reader-label="Math progress">
          <div className="math-progress-summary">
            <span className="practice-page-label">Daily practice · {payload.digest.date}</span>
            <h3>{completed} of {cards.length} complete</h3>
            <progress aria-label="Today's problems" max={cards.length || 1} value={completed} />
            <p>Opening a worked solution counts as completion. Unopened problems carry over to tomorrow.</p>
            <h3>{done.toLocaleString("en-US")} of {total.toLocaleString("en-US")} in the catalog</h3>
            <progress aria-label="All exercises" max={total || 1} value={done} />
            <p>{days ? `${(total - done).toLocaleString("en-US")} left · ${days} more ${days === 1 ? "day" : "days"} at ${pace} per day.` : total ? "Catalog complete." : "No catalog exercises available."}</p>
            {cards.some(({problem}) => !problem.exerciseId) && <p>Legacy problems count toward today's set only.</p>}
            {cards.length < pace && days > 0 && <p>Only {cards.length} problems are ready for this set.</p>}
          </div>
        </div>
      </>}
    </section>
  );
}
