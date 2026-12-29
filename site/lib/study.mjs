// All interaction is local: no model-supplied expressions.
export const controls = {
  grpo: ["Fourth reward", 0, 3, 0.1, 2],
  ppo: ["Clip ε", 0, 0.5, 0.05, 0.2],
  integration: ["Upper limit b", 0, 2, 0.05, 1],
  projection: ["Direction (°)", 0, 90, 1, 30],
  descent: ["Learning rate", 0, 2, 0.05, 0.3],
  conditional: ["Prevalence", 0, 1, 0.01, 0.1],
};

const round = x => Number(x.toFixed(3));
const range = n => Array.from({length: n}, (_, i) => i);

export function demo(kind, p, negative = false) {
  switch (kind) {
    case "grpo": {
      const rewards = [0, 1, 1, p], mean = (2 + p) / 4;
      const sd = Math.sqrt(rewards.reduce((s, r) => s + (r - mean) ** 2, 0) / 4);
      return { kind: "table", labels: ["Reward", "Advantage"],
        values: rewards.map(r => [r, (r - mean) / sd]),
        note: "Group mean " + round(mean) + " · population SD " + round(sd) + ". Subtract the mean, then divide by SD." };
    }
    case "ppo": {
      const a = negative ? -1 : 1;
      return {kind: "line", labels: ["Policy ratio", "Objective"],
        values: range(41).map(i => [i / 20, Math.min(i / 20 * a, (1 + a * p) * a)]),
        note: "A = " + a + ". Improvement stops at ratio " + round(1 + a * p) + "." };
    }
    case "integration":
      return {kind: "line", labels: ["x", "x²"], shade: p, values: range(41).map(i => [i / 20, (i / 20) ** 2]),
        note: "Area from 0 to b = b³ / 3 = " + round(p ** 3 / 3)};
    case "projection": {
      const t = p * Math.PI / 180, x = Math.cos(t), y = Math.sin(t), d = 3*x + 2*y;
      return {kind: "geometry", labels: ["x", "y"], projection: true,
        values: [[0,0], [3,2], [d*x,d*y], [0,0]],
        note: "Projection of (3, 2) onto u: (v · u)u = (" + round(d*x) + ", " + round(d*y) + ")."};
    }
    case "descent":
      return {kind: "line", labels: ["Step", "x"], values: range(11).map(i => [i, 2 * (1-p)**i]),
        note: "For f(x) = x²/2, each step multiplies x by " + round(1-p) + "."};
    case "conditional": {
      const positive = 0.9*p + 0.1*(1-p);
      return {kind:"graph", labels:["Total 1", "D: "+round(p), "No D: "+round(1-p),
        "D, +: "+round(.9*p), "D, −: "+round(.1*p), "No D, +: "+round(.1*(1-p)), "No D, −: "+round(.9*(1-p))],
        values:[[0,1],[0,2],[1,3],[1,4],[2,5],[2,6]],
        note: "Sensitivity and specificity 90%. P(D | +) = " + round(.9*p) + " / " + round(positive) + " ≈ " + round(.9*p/positive)};
    }
  }
}
