import MarkdownIt from "markdown-it";
import katex from "katex";

// Keep generated HTML inert and don't load external images from model output.
const markdown = new MarkdownIt({ html: false, breaks: true }).disable("image");

// Consume TeX as a single token before Markdown interprets backslashes,
// subscripts or stars. Models often put a display equation mid-paragraph.
const formula = /\$\$((?:\\.|[^\\$]|\$(?!\$))+?)\$\$|\$((?:\\.|[^\\$\n])+?)\$|\\\((.+?)\\\)|\\\[([\s\S]+?)\\\]/y;
markdown.inline.ruler.before("escape", "formula", (state, silent) => {
  formula.lastIndex = state.pos;
  const match = formula.exec(state.src);
  if (!match || formula.lastIndex > state.posMax) return false;
  if (!silent) {
    const [, block, inline, parens, brackets] = match;
    const token = state.push("formula", "span", 0);
    token.content = block ?? inline ?? parens ?? brackets;
    token.meta = { display: Boolean(block || brackets) };
  }
  state.pos = formula.lastIndex;
  return true;
});

markdown.renderer.rules.formula = (tokens, index) => {
  const { content, meta } = tokens[index];
  const html = katex.renderToString(content, {
    displayMode: meta.display,
    throwOnError: false,
    trust: false,
    maxSize: 50,
  });
  return '<span class="' + (meta.display ? "math-display" : "math-inline") + '">' + html + "</span>";
};

export function renderMathMarkdown(text, inline = false) {
  return inline ? markdown.renderInline(text) : markdown.render(text);
}

// The outer ordered list already supplies this number. Preserve part labels
// such as "(a)" and "Part 2", even when they follow a step number.
export function stepTitle(label, number) {
  const prefix = label.match(/^\s*(?:(?:step|шаг)\s+)?(\d+)[.):]\s+/i);
  return Number(prefix?.[1]) === number ? label.slice(prefix[0].length) : label;
}
