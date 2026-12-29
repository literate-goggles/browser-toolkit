"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { readerIndex } from "@/lib/reader.mjs";
import DailyAppControls from "./DailyAppControls";

const shortcuts = new Map([
  ["french", "practice-heading:0"],
  ["chess", "opening-page-1"],
  ["math", "math-page-1"],
]);

const today = () => new Date().toISOString().slice(0, 10);

function saveBookmark(bookmark, key) {
  try {
    localStorage.setItem(key, JSON.stringify(bookmark));
  } catch {
    // Page turns still work without persistent storage.
  }
}

const cards = ".daily-french-card, .daily-history-card, .daily-saying-card, .daily-research-card, .math-subject-panel, .opening-page, .daily-car-card, .daily-riddle";
const interactive = "figure, dialog, a, button, input, select, textarea, summary, label, [role=button], [contenteditable], .chess-board-frame";

function readBookmark(key, day) {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved?.day === day) return saved;
    if (day === today() && saved?.day === new Date().toDateString()) {
      return { day: today(), page: saved.page, updatedAt: 1, pending: true };
    }
  } catch {
    // Storage can be unavailable in private browsing.
  }
  return null;
}

export default function DailyReader({ children, book = false, tools, onPageChange }) {
  const bookmarkKey = book ? "french-reader:bookmark" : "daily-reader:bookmark";
  const edition = book ? "french-book" : today();
  const content = useRef(null);
  const gesture = useRef(null);
  const [pages, setPages] = useState([]);
  const [pageKey, setPageKey] = useState(null);
  const [controls, setControls] = useState(false);
  const sequence = useRef(0);

  const sync = useCallback(async (local) => {
    const request = ++sequence.current;
    try {
      const response = await fetch(book ? "/api/daily/bookmark?book=true" : "/api/daily/bookmark", {
        cache: "no-store",
        redirect: "error",
        ...(local?.pending && {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ day: local.day, page: local.page, updatedAt: local.updatedAt }),
          keepalive: true,
        }),
      });
      if (!response.ok) return;
      const remote = await response.json();
      if (request !== sequence.current || remote.day !== edition || !remote.page) return;
      const current = readBookmark(bookmarkKey, edition);
      if (current?.updatedAt > remote.updatedAt && current.updatedAt !== local?.updatedAt) return;
      saveBookmark(remote, bookmarkKey);
      setPageKey(remote.page);
    } catch {
      // The next reconnect or resume retries only the last unsent turn.
    }
  }, [book, bookmarkKey, edition]);

  const turn = useCallback((page) => {
    const bookmark = { day: edition, page, updatedAt: Date.now(), pending: true };
    saveBookmark(bookmark, bookmarkKey);
    setPageKey(page);
    void sync(bookmark);
  }, [sync, edition, bookmarkKey]);

  useLayoutEffect(() => {
    content.current.scrollTop = 0;
    onPageChange?.();
  }, [pageKey, onPageChange]);

  useEffect(() => {
    const root = content.current;
    let day = today();
    function restore() {
      if (document.hidden) return;
      if (today() !== day) {
        setControls(false);
        day = today();
      }
      const bookmark = readBookmark(bookmarkKey, edition);
      setPageKey(bookmark?.page || null);
      void sync(bookmark);
    }
    const url = new URL(location.href);
    const shortcut = !book && shortcuts.get(url.searchParams.get("section"));
    if (shortcut) {
      turn(shortcut);
      url.searchParams.delete("section");
      history.replaceState(history.state, "", url);
    } else {
      restore();
    }
    document.addEventListener("visibilitychange", restore);
    window.addEventListener("pageshow", restore);
    window.addEventListener("focus", restore);
    window.addEventListener("online", restore);

    function collect() {
      const next = [...root.children].flatMap((section) => {
        const items = [...section.querySelectorAll(cards)];
        const sectionKey = section.getAttribute("aria-labelledby") || section.classList[0];
        return (items.length ? items : [section]).map((element, position) => ({
          key: element.id || `${sectionKey}:${position}`,
          sectionKey,
          section,
          element,
          label: element.dataset.readerLabel ||
            element.querySelector("h3, blockquote, h2, h1")?.textContent ||
            section.querySelector("h2")?.textContent || "Daily brief",
        }));
      });
      setPages(next);
    }
    collect();
    const observer = new MutationObserver(collect);
    observer.observe(root, { subtree: true, childList: true });
    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", restore);
      window.removeEventListener("pageshow", restore);
      window.removeEventListener("focus", restore);
      window.removeEventListener("online", restore);
    };
  }, [sync, turn, book, bookmarkKey, edition]);

  // Keep the requested page while its section is still loading.
  const index = readerIndex(pages, pageKey);
  const active = pages[index];
  useEffect(() => {
    if (active?.key.includes(":paper:") && /^(research-heading|rewind-heading):\d+$/.test(pageKey)
        && pageKey.startsWith(active.sectionKey + ":")) turn(active.key);
  }, [active, pageKey, turn]);
  useLayoutEffect(() => {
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

  const go = useCallback((next) => {
    if (!pages[next]) return;
    turn(pages[next].key);
    content.current.scrollTop = 0;
  }, [pages, turn]);

  useEffect(() => {
    function onKeyDown(event) {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.isComposing) return;
      if (event.key === "Escape") {
        setControls(false);
        return;
      }
      if (event.target.closest(interactive) || window.getSelection()?.toString()) return;
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        go(index + (event.key === "ArrowLeft" ? -1 : 1));
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [go, index]);

  return (
    <div className="daily-reader">
      <div
        className="daily-dashboard"
        ref={content}
        onPointerDown={(event) => {
          gesture.current = null;
          if (!event.isPrimary || event.button !== 0 || event.target.closest(interactive)) return;
          gesture.current = [event.clientX, event.clientY];
        }}
        onPointerCancel={() => { gesture.current = null; }}
        onPointerUp={(event) => {
          if (!gesture.current || !event.isPrimary) return;
          const [x, y] = gesture.current;
          gesture.current = null;
          if (event.target.closest(interactive) ||
              Math.abs(event.clientX - x) > 12 || Math.abs(event.clientY - y) > 12 ||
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
          {book ? <a href="/">Back to Daily</a> : <a href="/french-reader/">French book</a>}
          {!book && <a href="/spending/">AI spending</a>}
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
        {book ? tools : <DailyAppControls />}
      </nav>
      {!controls && <button className="daily-reader-show" aria-label="Show reading controls" onClick={() => setControls(true)}>☰</button>}
    </div>
  );
}
