"use client";

import { useEffect } from "react";
import { pageStep } from "@/lib/reader.mjs";

export default function ReaderArrows({ index, count, go }) {
  useEffect(() => {
    function onKeyDown(event) {
      const step = pageStep(event);
      if (!step || window.getSelection()?.toString() || document.querySelector("dialog[open]")) return;
      event.preventDefault();
      go(index + step);
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [go, index]);

  return (
    <nav className="reader-arrows" aria-label="Page shortcuts">
      <button type="button" aria-label="Previous page" aria-keyshortcuts="ArrowLeft"
        title="Previous page (←)" disabled={index === 0} onClick={() => go(index - 1)}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
      </button>
      <button type="button" aria-label="Next page" aria-keyshortcuts="ArrowRight"
        title="Next page (→)" disabled={index >= count - 1} onClick={() => go(index + 1)}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
      </button>
    </nav>
  );
}
