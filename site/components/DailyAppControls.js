"use client";

import { useEffect, useState } from "react";

export function useOffline() {
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    const update = () => setOffline(!navigator.onLine);
    update();
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  return offline;
}

export default function DailyAppControls() {
  const offline = useOffline();
  const [install, setInstall] = useState(null);

  useEffect(() => {
    function prompt(event) {
      event.preventDefault();
      setInstall(event);
    }
    const installed = () => setInstall(null);
    window.addEventListener("beforeinstallprompt", prompt);
    window.addEventListener("appinstalled", installed);
    return () => {
      window.removeEventListener("beforeinstallprompt", prompt);
      window.removeEventListener("appinstalled", installed);
    };
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    const london = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/London" });
    const day = london.format();
    function refresh() {
      if (!document.hidden && london.format() !== day) location.reload();
    }
    const timer = setInterval(refresh, 60_000);
    window.addEventListener("online", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearInterval(timer);
      window.removeEventListener("online", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, []);

  if (!install && !offline) return null;
  return (
    <div className="daily-app-controls">
      {offline && <span role="status">No connection</span>}
      {install && !offline && (
        <button type="button" onClick={() => {
          void install.prompt();
          setInstall(null);
        }}>Install Daily</button>
      )}
    </div>
  );
}
