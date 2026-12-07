"use client";

import { useEffect, useRef, useState } from "react";

const cards = ".daily-french-card, .daily-history-card, .daily-saying-card, .daily-research-card, .math-subject-panel, .daily-car-card";

export default function DailyReader({ children }) {
  const content = useRef(null);
  const gesture = useRef(null);
  const activeElement = useRef(null);
  const [pages, setPages] = useState([]);
  const [page, setPage] = useState(0);
  const [controls, setControls] = useState(false);

  useEffect(() => {
    const root = content.current;
    function collect() {
      const next = [...root.children].flatMap((section) => {
        const items = [...section.querySelectorAll(cards)];
        return (items.length ? items : [section]).map((element) => ({
          section,
          element,
          label: element.dataset.readerLabel ||
            element.querySelector("h3, blockquote, h2, h1")?.textContent ||
            section.querySelector("h2")?.textContent || "Daily brief",
        }));
      });
      const retained = next.findIndex(({ element }) => element === activeElement.current);
      if (retained >= 0) setPage(retained);
      setPages(next);
    }
    collect();
    const observer = new MutationObserver(collect);
    observer.observe(root, { subtree: true, childList: true });
    return () => observer.disconnect();
  }, []);

  const index = Math.min(page, Math.max(0, pages.length - 1));
  const active = pages[index];
  useEffect(() => {
    activeElement.current = active?.element;
    for (const { section, element } of pages) {
      section.dataset.readerSection = section === active?.section ? "current" : "hidden";
      if (element !== section) {
        element.dataset.readerPage = element === active?.element ? "current" : "hidden";
      }
    }
    return () => {
      for (const { section, element } of pages) {
        delete section.dataset.readerSection;
        delete element.dataset.readerPage;
      }
    };
  }, [pages, active]);

  function go(next) {
    setPage(Math.max(0, Math.min(next, pages.length - 1)));
    content.current.scrollTop = 0;
  }

  return (
    <div className="daily-reader">
      <div
        className="daily-dashboard"
        ref={content}
        onPointerDown={(event) => {
          gesture.current = null;
          if (event.pointerType !== "touch" || !event.isPrimary ||
              event.target.closest("a, button, input, select, textarea, summary, label, [role=button], .chess-board-frame")) return;
          gesture.current = [event.clientX, event.clientY];
        }}
        onPointerCancel={() => { gesture.current = null; }}
        onPointerUp={(event) => {
          if (!gesture.current || !event.isPrimary) return;
          const [x, y] = gesture.current;
          gesture.current = null;
          if (Math.abs(event.clientX - x) > 12 || Math.abs(event.clientY - y) > 12 ||
              window.getSelection()?.toString()) return;
          const fraction = x / content.current.clientWidth;
          if (fraction < 0.25) go(index - 1);
          else if (fraction > 0.75) go(index + 1);
          else setControls((visible) => !visible);
        }}
      >
        {children}
      </div>
      <nav className="daily-reader-controls" aria-label="Reading controls" data-open={controls}>
        <div className="daily-reader-controls-heading">
          <span aria-live="polite">Page {pages.length ? index + 1 : 0} of {pages.length}</span>
          <button type="button" aria-label="Hide reading controls" onClick={() => setControls(false)}>×</button>
        </div>
        <div className="daily-reader-progress" aria-hidden="true">
          <span style={{ width: `${pages.length ? (index + 1) / pages.length * 100 : 0}%` }} />
        </div>
        <div className="daily-reader-actions">
          <button type="button" aria-label="Previous page" disabled={index === 0} onClick={() => go(index - 1)}>←</button>
          <label>
            <select aria-label="Go to page" value={index} onChange={(event) => go(Number(event.target.value))}>
              {pages.map(({ label }, i) => <option key={i} value={i}>{i + 1} · {label}</option>)}
            </select>
            <span aria-hidden="true">⌄</span>
          </label>
          <button type="button" aria-label="Next page" disabled={index >= pages.length - 1} onClick={() => go(index + 1)}>→</button>
        </div>
      </nav>
      {!controls && <button className="daily-reader-show" aria-label="Show reading controls" onClick={() => setControls(true)}>☰</button>}
    </div>
  );
}
