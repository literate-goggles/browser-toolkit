import test from "node:test";
import assert from "node:assert/strict";
import { pageAt, paginate, tapZone } from "../lib/book.mjs";

const chapters = [
  { rows: [
    { id: 1, paragraph: 1, text: "A door closes.", glosses: ["", "дверь", "закрывается"] },
    { id: 2, paragraph: 1, text: "The window opens." },
    { id: 3, paragraph: 2, text: "A new line." },
  ] },
  { rows: [{ id: 1, paragraph: 1, text: "The next chapter." }] },
];
const measure = (str, px) => str.length * px * 0.5;

test("all words are preserved across pages, font sizes and chapter boundaries", () => {
  for (const [width, height, size] of [[115, 80, 18], [310, 120, 26], [740, 520, 20]]) {
    const { pages } = paginate(chapters, width, height, size, measure);
    const words = pages.flatMap(page => page.lines.flatMap(line => line.words));
    assert.equal(words.map(w => w.word).join(" "), "A door closes. The window opens. A new line. The next chapter.");
    assert.deepEqual(words.slice(0, 3).map(w => w.gloss), ["", "дверь", "закрывается"]);
    for (const page of pages) {
      assert.ok(page.height <= height);
      assert.equal(pages[pageAt(pages, page.chapter + ":" + page.offset)], page);
    }
    assert.equal(pages[pageAt(pages, "1:0")].lines[0].words[0].word, "The");
    assert.equal(pageAt(pages, "fr-3"), pageAt(pages, "0:6"));
  }
});

test("left, middle, and right taps are distinct", () => {
  assert.deepEqual([15, 195, 370].map(x => tapZone(x, 390)), [-1, 0, 1]);
});
