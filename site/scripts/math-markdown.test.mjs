import test from "node:test";
import assert from "node:assert/strict";
import { renderMathMarkdown as render, stepTitle } from "../lib/math-markdown.mjs";

test("step headings keep part labels and typeset variables", () => {
  const title = stepTitle("5. Part 2: Expand with fixed $V$", 5);
  assert.equal(title, "Part 2: Expand with fixed $V$");
  assert.match(render(title, true), /^Part 2: Expand with fixed <span class="math-inline">/);
  assert.equal(stepTitle("Step 6: Explain", 6), "Explain");
  assert.equal(stepTitle("Шаг 1. Найдём", 1), "Найдём");
  assert.equal(stepTitle("(a) Establish", 1), "(a) Establish");
  assert.equal(stepTitle("3.14 is an approximation", 3), "3.14 is an approximation");
});

test("Markdown can wrap math without parsing the contents of formulas or code", () => {
  const html = render("**No solutions** since $0=1$.\n\n**For $x_i$**: $$x_i^2 + x_j^2$$ and `$y$`");
  assert.match(html, /<strong>No solutions<\/strong>/);
  assert.match(html, /<strong>For <span class="math-inline">/);
  assert.match(html, /<span class="math-display">/);
  assert.match(html, /<code>\$y\$<\/code>/);
  assert.doesNotMatch(html, /katex-error|\*\*/);
});

test("alternate delimiters and unsafe markup", () => {
  const html = render(String.raw`\(x\) and \[y\] <script>1</script> ![x](https://example.org/a)`);
  assert.match(html, /math-inline/);
  assert.match(html, /math-display/);
  assert.doesNotMatch(html, /<script|<img/);
});
