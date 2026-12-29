// The same small arithmetic vocabulary as api/visuals.py. No code or DOM access.
const unary = { sqrt: Math.sqrt, abs: Math.abs, exp: Math.exp, log: Math.log,
  sin: Math.sin, cos: Math.cos, floor: Math.floor, neg: x => -x };
const binary = { "+": (a,b) => a+b, "-": (a,b) => a-b, "*": (a,b) => a*b,
  "/": (a,b) => a/b, pow: Math.pow, min: Math.min, max: Math.max };

export function expression(source, [a,b,c], s) {
  const tokens = source.trim().split(/\s+/);
  if (tokens.length > 64) throw Error("Expression too long");
  return x => {
    const vars = {a,b,c,s,x,pi: Math.PI}, stack = [];
    for (const token of tokens) {
      if (Object.hasOwn(binary, token)) {
        const right = stack.pop();
        stack.push(binary[token](stack.pop(), right));
      } else if (Object.hasOwn(unary, token)) stack.push(unary[token](stack.pop()));
      else stack.push(Object.hasOwn(vars, token) ? vars[token] : Number(token));
      if (!Number.isFinite(stack.at(-1))) return NaN;
    }
    return stack.length === 1 ? stack[0] : NaN;
  };
}

export function sample(fn, [left,right,low,high]) {
  const runs = [];
  let run;
  for (let i=0; i<=320; i++) {
    const x = left + (right-left)*i/320, y = fn(x);
    if (!Number.isFinite(y)) { run = null; continue; }
    if (!run || Math.abs(run.at(-1)[1]-y) > high-low) {
      run = [];
      runs.push(run);
    }
    run.push([x,y]);
  }
  return runs;
}
