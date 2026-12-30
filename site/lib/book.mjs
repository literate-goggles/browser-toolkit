// Punctuation remains part of its word. Both display modes use the same lines.
export function paginate(chapters, width, height, size, measure) {
  const pages = [];
  const lineHeight = Math.round(size * 1.78);
  const headingHeight = Math.max(0, Math.min(2 * lineHeight, height - lineHeight));
  const glossSize = Math.max(10, Math.round(size * 0.55));
  const gap = size * 0.24;
  for (const [chapter, { rows }] of chapters.entries()) {
    let page, line, used, paragraph, offset = 0;
    for (const row of rows) {
      for (const [index, word] of row.text.split(/\s+/).entries()) {
        const gloss = row.glosses?.[index] || "";
        const main = measure(word, size, false);
        const small = gloss ? measure(gloss, glossSize, true) : 0;
        // Reserve enough room for the gloss in both modes. Keep very short
        // source words readable when their translations are much longer.
        const slot = Math.min(width, Math.max(main, small * 0.72));
        const first = paragraph !== row.paragraph;
        if (first || used + gap + slot > width) {
          if (line && !first) line.justify = true;
          const margin = first ? Math.round(size * 0.65) : 0;
          if (!page || page.height + margin + lineHeight > height) {
            const heading = offset === 0 ? headingHeight : 0;
            page = { chapter, offset, lines: [], heading, height: heading };
            pages.push(page);
          }
          const before = page.lines.length ? margin : 0;
          used = first ? Math.min(size * 1.2, width - slot) : 0;
          line = { before, indent: used, words: [] };
          page.lines.push(line);
          page.height += before + lineHeight;
        }
        if (line.words.length) used += gap;
        line.words.push({ word, gloss, row, slot, scale: Math.min(1, slot / main),
          glossScale: small ? Math.min(1, (slot + gap * 0.4) / small) : 1 });
        used += slot;
        paragraph = row.paragraph;
        offset++;
      }
    }
    if (page) page.last = true;
  }
  return { pages, lineHeight, glossSize };
}

export function pageAt(pages, key) {
  // The original French reader saved the first sentence ID of each page.
  if (key?.startsWith("fr-")) {
    const id = Number(key.slice(3));
    return Math.max(0, pages.findIndex(page =>
      page.lines.some(line => line.words.some(word => word.row.id === id))));
  }
  const [chapter, offset] = (key || "0:0").split(":").map(Number);
  return Math.max(0, pages.findLastIndex(page => page.chapter === chapter && page.offset <= offset));
}

export function tapZone(x, width) {
  return x < width / 3 ? -1 : x > width * 2 / 3 ? 1 : 0;
}
