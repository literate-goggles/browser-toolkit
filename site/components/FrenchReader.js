"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import BookReader from "./BookReader";
import styles from "./FrenchReader.module.css";

export default function FrenchReader() {
  const [voice, setVoice] = useState("marin");
  const [status, setStatus] = useState("Preparing offline reading...");
  const [speed, setSpeed] = useState(1);
  const [playing, setPlaying] = useState(null);
  const [error, setError] = useState(null);
  const player = useRef(null);
  const current = useRef(null);

  useEffect(() => {
    if (process.env.NODE_ENV !== "production") return;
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
  }, [voice]);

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

  useEffect(() => stop, [stop]);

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

  function button(id) {
    return <>
      <button type="button" onClick={() => listen(id)}
        aria-label={(playing?.id === id ? "Stop" : "Play") + " sentence " + id}>
        {playing?.id !== id ? "▶ Listen" : playing.loading ? "Loading..." : "■ Stop"}
      </button>
      {error === id && <p role="alert">Playback failed. Tap Listen to retry.</p>}
    </>;
  }

  return <>
    <audio ref={player} onEnded={stop} />
    <BookReader audio={{ tools, stop, button }} />
  </>;
}
