import test from "node:test";
import assert from "node:assert/strict";
import { editionDay, editionNumber, readerIndex, paperPage, pageStep } from "../lib/reader.mjs";

test("reader shortcuts allow button focus but preserve editing and browser shortcuts", () => {
  const event = { key: "ArrowRight", target: { closest: () => null } };
  assert.equal(pageStep(event), 1);
  assert.equal(pageStep({ ...event, key: "ArrowLeft" }), -1);
  assert.equal(pageStep({ ...event, key: "ArrowUp" }), 0);
  for (const flag of ["defaultPrevented", "isComposing", "shiftKey", "ctrlKey", "altKey", "metaKey"]) {
    assert.equal(pageStep({ ...event, [flag]: true }), 0);
  }
  assert.equal(pageStep({ ...event, target: { closest: () => true } }), 0);
});

test("bookmarks and French cards change together at 02:00 UTC", () => {
  const cutoff = Date.parse("2027-01-01T02:00:00Z");
  const evening = Date.parse("2026-12-31T23:59:59Z");
  assert.equal(editionDay(cutoff - 1), "2026-12-31");
  assert.equal(editionNumber(cutoff - 1), editionNumber(evening));
  assert.equal(editionDay(cutoff), "2027-01-01");
  assert.equal(editionNumber(cutoff), editionNumber(evening) + 1);
});

test("late reviews preserve the current paper and distinguish Rewind", () => {
  const paper = (id, sectionKey = "research-heading") => ({sectionKey, key: paperPage(sectionKey, id)});
  const first = paper("2612.11111"), second = paper("blog:org/name");
  const pages = [first, second, paper("2612.11111", "rewind-heading")];
  const key = pages[readerIndex(pages, "research-heading:1")].key;
  assert.equal(key, second.key);
  pages.unshift(paper("2612.99999"));
  assert.equal(readerIndex(pages, key), 2);
  assert.equal(readerIndex(pages, first.key), 1);
  assert.equal(readerIndex(pages, pages[3].key), 3);
});
