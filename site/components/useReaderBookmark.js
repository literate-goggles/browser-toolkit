"use client";

import { useCallback, useRef, useState } from "react";
import { editionDay } from "@/lib/reader.mjs";

function saveBookmark(bookmark, key) {
  try {
    localStorage.setItem(key, JSON.stringify(bookmark));
  } catch {
    // Page turns still work without persistent storage.
  }
}

function readBookmark(key, day) {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved?.day === day) return saved;
    if (day === editionDay() && saved?.day === new Date().toDateString()) {
      return { day, page: saved.page, updatedAt: 1, pending: true };
    }
  } catch {
    // Storage can be unavailable in private browsing.
  }
  return null;
}

export default function useReaderBookmark(book = "") {
  const bookmarkKey = (book || "daily") + "-reader:bookmark";
  const [edition] = useState(() => book ? book + "-book" : editionDay());
  const url = "/api/daily/bookmark" + (book ? "?book=" + (book === "french" ? "true" : book) : "");
  const [pageKey, setPageKey] = useState(null);
  const sequence = useRef(0);

  const sync = useCallback(async (local) => {
    const request = ++sequence.current;
    try {
      const response = await fetch(url, {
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
  }, [url, bookmarkKey, edition]);

  const turn = useCallback((page) => {
    const bookmark = { day: edition, page, updatedAt: Date.now(), pending: true };
    saveBookmark(bookmark, bookmarkKey);
    setPageKey(page);
    void sync(bookmark);
  }, [sync, edition, bookmarkKey]);

  const restore = useCallback(() => {
    if (document.hidden || (!book && editionDay() !== edition)) return;
    const bookmark = readBookmark(bookmarkKey, edition);
    setPageKey(bookmark?.page || null);
    void sync(bookmark);
  }, [book, edition, bookmarkKey, sync]);

  return { edition, pageKey, turn, restore };
}
