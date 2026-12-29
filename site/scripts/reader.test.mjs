import test from "node:test";
import assert from "node:assert/strict";
import { readerIndex, paperPage } from "../lib/reader.mjs";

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
