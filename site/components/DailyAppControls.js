"use client";

import { useEffect, useState } from "react";

export function useOffline() {
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    const update = () => setOffline(!navigator.onLine);
    function connection({ data }) {
      if (data?.type === "reader-network") setOffline(data.offline || !navigator.onLine);
    }
    update();
    navigator.serviceWorker?.addEventListener("message", connection);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      navigator.serviceWorker?.removeEventListener("message", connection);
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  return offline;
}

export default function DailyAppControls() {
  const offline = useOffline();
  const [status, setStatus] = useState("Preparing offline reading...");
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
    if (!("serviceWorker" in navigator) || process.env.NODE_ENV !== "production") {
      setStatus("Online only");
      return;
    }
    const sw = navigator.serviceWorker;
    let active = true;
    const day = new Date().toISOString().slice(0, 10);
    function refresh() {
      if (document.hidden) return;
      if (!new Date().toISOString().startsWith(day)) {
        location.reload();
        return;
      }
      const script = document.querySelector('script[src^="/_next/static/chunks/app/page-"]');
      sw.controller?.postMessage({ type: "prepare-reader", script: script?.getAttribute("src") });
    }
    function onMessage({ data }) {
      if (data?.type === "reader-status") {
        setStatus(data.partial ? "Partial offline copy · research incomplete" :
          data.ready ? "Today is ready offline" : "Offline copy unavailable");
      }
    }
    sw.addEventListener("message", onMessage);
    sw.addEventListener("controllerchange", refresh);
    if (sw.controller) refresh();
    sw.register("/sw.js").catch(() => {
      if (active && !sw.controller) setStatus("Online only");
    });
    const timer = setInterval(refresh, 60_000);
    window.addEventListener("online", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      active = false;
      clearInterval(timer);
      sw.removeEventListener("message", onMessage);
      sw.removeEventListener("controllerchange", refresh);
      window.removeEventListener("online", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, []);

  return (
    <div className="daily-app-controls">
      <span role="status">{offline && !status.startsWith("Partial") ? "Offline · Reading only" : status}</span>
      {install && !offline && (
        <button type="button" onClick={() => {
          void install.prompt();
          setInstall(null);
        }}>Install Daily</button>
      )}
    </div>
  );
}
