// Daily is a private reader. Only these GETs can be replayed, and only on
// network failure. Never cache sign-in, spending, timers or mutations.
const prefix = "daily-reader-";
const today = () => new Date().toISOString().slice(0, 10);
const cacheName = () => prefix + today();
const bookCache = "french-chapter-1";
const bookPage = "/french-reader/";
const chapter = "/api/daily/french-reader";
const downloads = new Map();
const deck = "/vocab/vocab-fr-basic.json";
const dataPaths = ["/api/daily", "/api/daily/math", "/api/daily/riddles",
  "/api/daily/opening-names/pages", deck];
let preparing;
let generation = 0;

async function clean(all = false) {
  if (all) generation++;
  const names = await caches.keys();
  await Promise.all(names.filter(name => (all && name === bookCache) || name.startsWith(prefix) &&
    (all || name !== cacheName())).map(name => caches.delete(name)));
}

self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(Promise.all([clean(), clients.claim()])));

async function network(request) {
  // Do not mistake a redirect to Google (or a blocked cross-origin response)
  // for loss of connectivity.
  const response = await fetch(request, { redirect: "manual" });
  if (response.type === "opaqueredirect" || [401, 403].includes(response.status)) {
    await clean(true);
  }
  return response;
}

function carImage(url) {
  return url.origin === "https://thumb.wikimedia.org" && url.pathname.startsWith("/wikipedia/");
}

async function saveImages(cache, cars) {
  // Optional: a missing Wikimedia thumbnail should never block offline reading.
  await Promise.allSettled(cars.map(async ({ imageUrl }) => {
    if (!imageUrl || !carImage(new URL(imageUrl)) || await cache.match(imageUrl)) return;
    const image = await fetch(imageUrl, { credentials: "omit", referrerPolicy: "no-referrer",
      signal: AbortSignal.timeout(8000) });
    if (image.ok && image.headers.get("content-type")?.startsWith("image/")) {
      await cache.put(imageUrl, image);
    }
  }));
}

async function saveData(cache, path, response) {
  if (!response.ok) return false;
  const data = await response.clone().json();
  if (path === deck ? !data.items?.length :
      (data.digest?.date ?? data.date) !== today() || data.stale || data.preparing) return false;
  await cache.put(path, response);
  if (path === "/api/daily") await saveImages(cache, data.digest.cars || []);
  return true;
}

async function saveShell(cache, path = "/") {
  const page = await network(new Request(new URL(path, location.origin), { cache: "no-store" }));
  if (!page.ok || !page.headers.get("content-type")?.includes("text/html")) throw Error("No reader");
  const html = await page.clone().text();
  const assets = new Set(Array.from(html.matchAll(/(?:src|href)="(\/_next\/static\/[^"]+\.(?:js|css))"/g), m => m[1]));
  if (![...assets].some(path => /\/app\/(?:french-reader\/)?page-/.test(path))) throw Error("Invalid reader");
  await Promise.all([...assets].map(async path => {
    const response = await network(path);
    if (!response.ok) throw Error("Missing asset");
    if (path.endsWith(".css")) {
      const css = await response.clone().text();
      const fonts = Array.from(css.matchAll(/url\(["']?(\/_next\/static\/[^)"']+\.woff2)/g), m => m[1]);
      await cache.addAll([...new Set(fonts)]);
    }
    await cache.put(path, response);
  }));
  // Publish the entry point last so a failed update leaves the previous build usable.
  await cache.put(path, page);
}

async function prepare(script) {
  const token = generation;
  await clean();
  const cache = await caches.open(cacheName());
  if (token !== generation) return false;
  const keys = new Set((await cache.keys()).map(key => new URL(key.url).pathname));
  const cached = await cache.match("/api/daily");
  const partial = async response => {
    if (!response) return false;
    const {digest} = await response.json();
    return ["pending", "failed"].includes(digest?.researchStatus);
  };
  const incomplete = await partial(cached);
  const missing = dataPaths.filter(path => !keys.has(path) || (path === "/api/daily" && incomplete));
  const jobs = missing.map(async path => saveData(cache, path, await network(path)));
  if (!keys.has("/") || !keys.has(script)) jobs.push(saveShell(cache).then(() => true));
  const result = await Promise.allSettled(jobs);
  if (generation !== token) return false;
  if (await partial(await cache.match("/api/daily"))) return "partial";
  return result.every(item => item.value === true);
}

async function prepareBook({ voice, script }, notify) {
  const token = generation;
  const cache = await caches.open(bookCache);
  if (token !== generation) return;
  const keys = new Set((await cache.keys()).map(key => new URL(key.url).pathname));
  if (!keys.has(bookPage) || !keys.has(script)) await saveShell(cache, bookPage);
  let response = await cache.match(chapter);
  if (!response) {
    response = await network(chapter);
    if (!response.ok) throw Error("Chapter unavailable");
    await cache.put(chapter, response.clone());
  }
  const lines = await response.json();
  const missing = lines.map(line => chapter + "/" + line.id + "/audio/" + voice)
    .filter(path => !keys.has(path));
  let saved = lines.length - missing.length;
  const progress = () => notify(saved === lines.length ? "Chapter 1 · " + voice + " ready offline"
    : "Offline audio · " + saved + " / " + lines.length);
  progress();
  async function download() {
    while (missing.length && token === generation) {
      const path = missing.shift();
      const clip = await network(path);
      if (clip.status === 404) continue;
      if (!clip.ok || !clip.headers.get("content-type")?.startsWith("audio/")) throw Error("No audio");
      await cache.put(path, clip);
      if (++saved % 10 === 0) progress();
    }
  }
  await Promise.all(Array.from({ length: 4 }, download));
  progress();
}

self.addEventListener("message", event => {
  if (event.data?.type === "prepare-book" && new URL(event.source.url).pathname === bookPage) {
    const { voice } = event.data;
    if (!["marin", "cedar", "coral"].includes(voice)) return;
    if (!downloads.has(voice)) {
      const notify = status => clients.matchAll().then(list => {
        for (const client of list) client.postMessage({ type: "book-status", voice, status });
      });
      downloads.set(voice, prepareBook(event.data, notify)
        .catch(() => notify("Offline download incomplete · reconnect to resume"))
        .finally(() => downloads.delete(voice)));
    }
    event.waitUntil(downloads.get(voice));
    return;
  }
  if (event.data?.type !== "prepare-reader" || new URL(event.source.url).pathname !== "/") return;
  preparing ??= prepare(event.data.script).catch(() => false).finally(() => { preparing = null; });
  event.waitUntil(preparing.then(status => event.source.postMessage({
    type: "reader-status", ready: status === true, partial: status === "partial",
  })));
});

async function read(request, path) {
  try {
    return await network(request);
  } catch (error) {
    if (path === "/") await clean();
    const cached = await caches.match(path, { cacheName: cacheName() }) ||
      await caches.match(path, { cacheName: bookCache });
    if (cached && dataPaths.includes(path)) {
      const headers = new Headers(cached.headers);
      headers.set("X-Daily-Offline", "1");
      return new Response(cached.body, { headers });
    }
    if (cached) return cached;
    if (path !== "/") throw error;
    return new Response('<meta name="viewport" content="width=device-width"><title>Daily</title>' +
      '<main style="font:1.2rem system-ui;padding:8%;color:#102b2d"><h1>Daily</h1>' +
      '<p>Connect to load today&#39;s edition.</p><a href="/">Try again</a></main>',
      { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
  }
}

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET") return;
  if (request.destination === "image" && carImage(url)) {
    event.respondWith(caches.match(request, { cacheName: cacheName() })
      .then(saved => saved || fetch(request)));
    return;
  }
  if (url.origin !== location.origin) return;
  const path = url.pathname;
  if (/^\/auth\/(login|logout)\/?$/.test(path)) {
    event.respondWith(clean(true).then(() => fetch(request)));
    return;
  }
  if (path === bookPage && request.mode === "navigate" || path === chapter) {
    event.respondWith(read(request, path));
    return;
  }
  if (/^\/api\/daily\/french-reader\/\d+\/audio\/(marin|cedar|coral)$/.test(path)) {
    event.respondWith(caches.match(path, { cacheName: bookCache }).then(clip => clip || network(request)));
    return;
  }
  if (path === "/" && request.mode === "navigate") {
    event.respondWith(read(request, "/"));
    return;
  }
  if (url.search || !(dataPaths.includes(path) || path.startsWith("/_next/static/"))) return;
  const token = generation;
  const response = read(request, path);
  event.respondWith(response);
  // Refresh the saved edition after progress changes and normal polling.
  if (dataPaths.includes(path)) {
    event.waitUntil(response.then(async result => {
      if (!result.ok) return;
      const offline = result.headers.has("X-Daily-Offline");
      const copy = offline ? null : result.clone();
      if (path === "/api/daily/math" && event.clientId) {
        const client = await clients.get(event.clientId);
        client?.postMessage({ type: "reader-network", offline });
      }
      if (!copy || token !== generation) return;
      const cache = await caches.open(cacheName());
      if (token === generation) await saveData(cache, path, copy);
    }).catch(() => {}));
  }
});
