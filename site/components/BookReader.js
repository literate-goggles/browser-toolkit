"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { pageAt, paginate, tapZone } from "@/lib/book.mjs";
import useReaderBookmark from "./useReaderBookmark";
import ReaderArrows from "./ReaderArrows";
import styles from "./BookReader.module.css";

function layout(chapters, width, height, size) {
  if (!width || !height || !chapters.length) return { pages: [] };
  const context = document.createElement("canvas").getContext("2d");
  const widths = new Map();
  function measure(word, px, russian) {
    const key = px + ":" + word;
    if (!widths.has(key)) {
      context.font = russian ? px + "px system-ui" : px + 'px Georgia, "Times New Roman", serif';
      widths.set(key, Math.ceil(context.measureText(word).width));
    }
    return widths.get(key);
  }
  return paginate(chapters, width, height, size, measure);
}

export default function BookReader({ audio }) {
  const french = Boolean(audio);
  const book = french ? "french" : "orwell";
  const { pageKey, restore, turn } = useReaderBookmark(book);
  const [chapters, setChapters] = useState([]);
  const [failed, setFailed] = useState(false);
  const [study, setStudy] = useState(false);
  const [size, setSize] = useState(19);
  const [[width, height], setBounds] = useState([0, 0]);
  const area = useRef(null);
  const dialog = useRef(null);
  const stop = audio?.stop;
  const title = french ? "Harry Potter à l'école des sorciers" : "Nineteen Eighty-Four";
  const author = french ? "J.K. Rowling · Trad. Jean-François Ménard" : "George Orwell";

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/daily/" + book + "-reader", { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw Error();
        const data = await response.json();
        if (!data.length) throw Error();
        setChapters(french ? [{ name: "Chapitre 1 · Le survivant",
          rows: data.map(row => ({ ...row, text: row.french })) }] : data);
      }).catch(() => { if (!controller.signal.aborted) setFailed(true); });
    try {
      const saved = Number(localStorage.getItem("book-reader:size"));
      if (saved >= 16 && saved <= 26) setSize(saved);
    } catch {}
    const observer = new ResizeObserver(([entry]) => {
      setBounds([Math.floor(entry.contentRect.width), Math.floor(entry.contentRect.height)]);
    });
    observer.observe(area.current);
    restore();
    document.addEventListener("visibilitychange", restore);
    window.addEventListener("pageshow", restore);
    window.addEventListener("online", restore);
    return () => {
      controller.abort();
      observer.disconnect();
      document.removeEventListener("visibilitychange", restore);
      window.removeEventListener("pageshow", restore);
      window.removeEventListener("online", restore);
    };
  }, [book, french, restore]);

  const { pages, lineHeight, glossSize } = useMemo(
    () => layout(chapters, width, height, size), [chapters, width, height, size]);
  const index = useMemo(() => pageAt(pages, pageKey), [pages, pageKey]);
  const page = pages[index];
  const chapter = chapters[page?.chapter];
  const [part, chapterTitle] = chapter?.name.split(" · ") || [];
  const endLabel = french ? "Fin du chapitre" : part === "Appendix" ? "End of book" : "End of " + chapterTitle;
  const rows = page ? [...new Set(page.lines.flatMap(line => line.words.map(w => w.row)))] : [];
  const translated = rows.some(row => row.natural_ru);

  function go(target) {
    const next = pages[target];
    if (next && target !== index) turn(next.chapter + ":" + next.offset);
  }

  useEffect(() => { stop?.(); }, [pageKey, stop]);
  useEffect(() => {
    function keydown(event) {
      if (event.altKey || event.metaKey || event.ctrlKey || dialog.current?.open ||
          event.target.closest("select, input, button, a")) return;
      if (event.key === "Escape") setStudy(false);
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        setStudy(value => !value);
      }
    }
    document.addEventListener("keydown", keydown);
    return () => document.removeEventListener("keydown", keydown);
  }, []);

  return (
    <main className={styles.reader} data-study={study}>
      <div className={styles.paper} onClick={event => {
        if (!page || window.getSelection()?.toString()) return;
        const step = tapZone(event.clientX, event.currentTarget.clientWidth);
        if (step) go(index + step);
        else setStudy(value => !value);
      }}>
        <article className={styles.text} ref={area} lang={french ? "fr" : "en"}
          aria-label={chapter?.name} style={{ fontSize: size, "--gloss": glossSize + "px" }}>
          {page?.heading > 0 && (
            <h1 className={styles.chapter} style={{ height: page.heading }}>
              {page.heading >= 48 && <small>{part}</small>}
              <span>{chapterTitle}</span>
            </h1>
          )}
          {page?.lines.map((line, i) => (
            <div className={styles.line} key={i} style={{ height: lineHeight, marginTop: line.before,
              paddingLeft: line.indent, justifyContent: line.justify ? "space-between" : "flex-start" }}>
              {line.words.map(({ word, gloss, slot, scale, glossScale }, j) => (
                <span key={j} className={styles.word} style={{ width: slot }}>
                  {gloss && <span className={styles.gloss} lang="ru"
                    style={{ transform: "scaleX(" + glossScale + ")" }}>{gloss}</span>}
                  <span style={{ transform: "scaleX(" + scale + ")" }}>{word}</span>
                  {j < line.words.length - 1 && " "}
                </span>
              ))}
            </div>
          ))}
        </article>
        {page?.last && !study && <div className={styles.end} lang={french ? "fr" : "en"}>{endLabel}</div>}
        {page && <div className={styles.track}><div style={{ width: (index + 1) / pages.length * 100 + "%" }} /></div>}
      </div>
      {!page && <div className={styles.loading}>
        <a href="/">← Daily</a>
        <h1>{title}</h1>
        <p role="status">{failed ? "Couldn't open the book. Check your connection." : "Opening book…"}</p>
        {failed && <button onClick={() => location.reload()}>Try again</button>}
      </div>}
      {page && <>
        <ReaderArrows index={index} count={pages.length} go={go} />
        <button className={styles.access} aria-label="Toggle Russian glosses and controls"
          onClick={() => setStudy(value => !value)}>Aa</button>
        {study && <>
          <header className={styles.bar}>
            <a href="/" aria-label="Back to Daily">←</a>
            <div className={styles.heading}>
              <strong>{french ? "Harry Potter" : title}</strong>
              <span>{chapter.name}{!translated && " · English only"}</span>
              {!french && <select value={page.chapter} aria-label="Chapter" onChange={event => {
                turn(event.target.value + ":0");
              }}>
                {chapters.map((ch, i) => <option key={i} value={i}>{ch.name}</option>)}
              </select>}
            </div>
            {translated && <button onClick={() => dialog.current.showModal()} aria-label="Sentence translations">
              {french ? "▶ RU" : "RU"}
            </button>}
            <button disabled={size <= 16} aria-label="Smaller type" onClick={() => resize(-1)}>A−</button>
            <button disabled={size >= 26} aria-label="Larger type" onClick={() => resize(1)}>A+</button>
          </header>
          <nav className={styles.bar} aria-label="Book navigation">
            <button disabled={!index} aria-label="Previous page" onClick={() => go(index - 1)}>‹</button>
            <input type="range" min="1" max={pages.length} aria-label="Page"
              value={index + 1} onChange={event => go(Number(event.target.value) - 1)} />
            <span aria-live="polite">
              {page.last && <small className={styles.endNav}>{endLabel}</small>}
              {index + 1} / {pages.length}
            </span>
            <button disabled={index === pages.length - 1} aria-label="Next page" onClick={() => go(index + 1)}>›</button>
          </nav>
        </>}
        <dialog ref={dialog} className={styles.translations} onClose={stop}
          aria-label="Sentence translations">
          <header><div><strong>{title}</strong><small>{author}</small></div>
            <button aria-label="Close translations" onClick={() => dialog.current.close()}>×</button>
          </header>
          {audio?.tools}
          {rows.map(row => <section key={row.id}>
            <p lang={french ? "fr" : "en"}>{row.text}</p>
            {audio?.button(row.id)}
            <p lang="ru">{row.natural_ru}</p>
            {row.literal_ru && <p lang="ru"><b>Дословно: </b>{row.literal_ru}</p>}
          </section>)}
          {french && <a href="https://shop.vivlio.com/product/9781781101032_9781781101032_10066/harry-potter-a-lecole-des-sorciers">Extrait Vivlio</a>}
        </dialog>
      </>}
    </main>
  );

  function resize(delta) {
    setSize(size + delta);
    try { localStorage.setItem("book-reader:size", String(size + delta)); } catch {}
  }
}
