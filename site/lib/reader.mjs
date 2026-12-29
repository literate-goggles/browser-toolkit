// Match api/daily_clock.py regardless of the device's timezone.
export function editionNumber(now = Date.now()) {
  return Math.floor((now - 2 * 60 * 60 * 1000) / 86_400_000);
}

export function editionDay(now) {
  return new Date(editionNumber(now) * 86_400_000).toISOString().slice(0, 10);
}

export function paperPage(section, id) {
  return section + ":paper:" + encodeURIComponent(id);
}

export function readerIndex(pages, key) {
  const match = pages.findIndex(page => page.key === key);
  if (match >= 0) return match;
  // Old bookmarks identified cards by their zero-based section position.
  const legacy = /^(research-heading|rewind-heading):(\d+)$/.exec(key);
  if (legacy) {
    const paper = pages.filter(page => page.key.startsWith(legacy[1] + ":paper:"))[Number(legacy[2])];
    if (paper) return pages.indexOf(paper);
  }
  return Math.max(0, pages.findIndex(item => item.sectionKey + ":0" === key));
}
