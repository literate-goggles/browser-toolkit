"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import DailyReader from "./DailyReader";
import styles from "./FrenchReader.module.css";

// Stable sentence boundaries make the same bookmark work on a phone and a PC.
function paginate(sentences) {
  const pages = [];
  let length = 0;
  for (const sentence of sentences) {
    if (!pages.length || pages.at(-1).length >= 5 || length + sentence.french.length > 420) {
      pages.push([]);
      length = 0;
    }
    pages.at(-1).push(sentence);
    length += sentence.french.length;
  }
  return pages;
}

export default function FrenchReader() {
  const [pages, setPages] = useState([]);
  const [failed, setFailed] = useState(false);
  const [voice, setVoice] = useState("marin");
  const [status, setStatus] = useState("Preparing offline reading...");
  const [speed, setSpeed] = useState(1);
  const [playing, setPlaying] = useState(null);
  const [error, setError] = useState(null);
  const player = useRef(null);
  const current = useRef(null);

  useEffect(() => {
    if (!pages.length || process.env.NODE_ENV !== "production") return;
    const sw = navigator.serviceWorker;
    if (!sw) {
      setStatus("Online only");
      return;
    }
    let active = true;
    function prepare() {
      if (!active || !sw.controller) return;
      const script = document.querySelector('script[src^="/_next/static/chunks/app/french-reader/page-"]');
      sw.controller.postMessage({ type: "prepare-book", voice, script: script?.getAttribute("src") });
    }
    function message({ data }) {
      if (data?.type === "book-status" && data.voice === voice) setStatus(data.status);
    }
    setStatus("Preparing offline reading...");
    sw.addEventListener("message", message);
    sw.addEventListener("controllerchange", prepare);
    window.addEventListener("online", prepare);
    sw.register("/sw.js").then(prepare).catch(() => {
      if (!sw.controller) setStatus("Online only");
      else prepare();
    });
    return () => {
      active = false;
      sw.removeEventListener("message", message);
      sw.removeEventListener("controllerchange", prepare);
      window.removeEventListener("online", prepare);
    };
  }, [pages, voice]);

  const stop = useCallback(() => {
    current.current?.abort();
    current.current = null;
    const audio = player.current;
    if (audio?.src) {
      audio.pause();
      URL.revokeObjectURL(audio.src);
      audio.removeAttribute("src");
    }
    setPlaying(null);
    setError(null);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/daily/french-reader", { cache: "no-store", signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw Error();
        const data = await response.json();
        if (!data.length) throw Error();
        setPages(paginate(data));
      }).catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => { controller.abort(); stop(); };
  }, [stop]);

  async function listen(id) {
    stop();
    if (playing?.id === id) return;
    const controller = new AbortController();
    current.current = controller;
    setPlaying({ id, loading: true });
    try {
      const url = "/api/daily/french-reader/" + id + "/audio/" + voice;
      const options = { signal: controller.signal, redirect: "error" };
      let response = await fetch(url, options);
      if (response.status === 404) response = await fetch(url, { ...options, method: "POST" });
      if (!response.ok) throw Error();
      const blob = await response.blob();
      if (controller.signal.aborted) return;
      const audio = player.current;
      audio.src = URL.createObjectURL(blob);
      audio.playbackRate = speed;
      await audio.play();
      if (!controller.signal.aborted) setPlaying({ id, loading: false });
    } catch {
      if (!controller.signal.aborted) {
        stop();
        setError(id);
      }
    }
  }

  if (!pages.length) return (
    <main className={styles.page}>
      <a href="/">← Daily</a>
      <p role="status">{failed ? "Couldn't open Chapter 1. Check your connection." : "Opening Chapter 1..."}</p>
      {failed && <button onClick={() => location.reload()}>Try again</button>}
    </main>
  );

  const tools = (
    <>
    <div className={styles.tools}>
      <label>Voice <select value={voice} onChange={event => { stop(); setVoice(event.target.value); }}>
        <option value="marin">Marin</option>
        <option value="cedar">Cedar</option>
        <option value="coral">Coral</option>
      </select></label>
      <label>Speed <select value={speed} onChange={event => {
        const rate = Number(event.target.value);
        setSpeed(rate);
        player.current.playbackRate = rate;
      }}>
        {[0.7, 0.85, 1, 1.15].map(rate => <option key={rate} value={rate}>{rate}×</option>)}
      </select></label>
    </div>
    <span role="status">{status}</span>
    </>
  );

  return (
    <main>
      <audio ref={player} onEnded={stop} />
      <DailyReader book tools={tools} onPageChange={stop}>
        {pages.map((page, index) => (
          <section className={styles.page} key={page[0].id} id={"fr-" + page[0].id}
            data-reader-label={page[0].french.slice(0, 60)}>
            <header><span>Chapitre 1 · Le survivant</span><span>{index + 1} / {pages.length}</span></header>
            {index === 0 && <>
              <h1 lang="fr">Harry Potter à l'école des sorciers</h1>
              <p>J.K. Rowling · Traduction de Jean-François Ménard</p>
              <p>Tap the edges to turn. Tap the center for voices, speed and pages.</p>
            </>}
            {page.map(({ id, french, natural_ru, literal_ru }) => (
              <article key={id}>
                <p lang="fr">{french}</p>
                <div className={styles.actions}>
                  <button type="button" onClick={() => listen(id)}
                    aria-label={(playing?.id === id ? "Stop" : "Play") + " sentence " + id}>
                    {playing?.id !== id ? "▶ Listen" : playing.loading ? "Loading..." : "■ Stop"}
                  </button>
                  <details open>
                    <summary>Перевод</summary>
                    <p lang="ru">{natural_ru || "Перевод готовится"}</p>
                  </details>
                  <details open>
                    <summary>Дословно</summary>
                    <p lang="ru">{literal_ru || "Перевод готовится"}</p>
                  </details>
                </div>
                {error === id && <p role="alert">Playback failed. Tap Listen to retry.</p>}
              </article>
            ))}
            {index === pages.length - 1 && <footer>
              Fin du chapitre · <a href="https://shop.vivlio.com/product/9781781101032_9781781101032_10066/harry-potter-a-lecole-des-sorciers">Extrait Vivlio</a> · <a href="/">Daily</a>
            </footer>}
          </section>
        ))}
      </DailyReader>
    </main>
  );
}
