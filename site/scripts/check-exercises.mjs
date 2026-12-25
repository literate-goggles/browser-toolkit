// Use the reader's delimiters and KaTeX version before admitting any statements.
import katex from "katex";
import { readFileSync } from "node:fs";

const invalid = [];
for (const [id, text] of JSON.parse(readFileSync(0, "utf8"))) {
  try {
    for (const [index, part] of text.split(/(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$)/g).entries()) {
      if (!(index % 2)) {
        if (part.includes("$") || /\\[a-zA-Z]+/.test(part)) throw Error("unwrapped math");
        continue;
      }
      const n = part.startsWith("$$") ? 2 : 1;
      katex.renderToString(part.slice(n, -n), {displayMode:n === 2, strict:"ignore", trust:false, throwOnError:true});
    }
  } catch {
    invalid.push(id);
  }
}
process.stdout.write(JSON.stringify(invalid));
