// All interaction is local: no model-supplied expressions.
export const controls = {
  prefixes: ["Student detour probability", 0, 1, .05, .3],
  token: ["Teacher probability", .05, .95, .05, .6],
  ess: ["Fourth weight", 1, 25, 1, 7],
  pass: ["Attempts k", 1, 24, 1, 2],
  failure: ["Single-attempt success", 0, 1, .01, .1],
  handoff: ["Handoff cost", 0, 10, 1, 2],
  parallel: ["Worker B steps", 1, 12, 1, 4],
  curvature: ["Penalty γ", 0, 3, .1, 2],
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
    case "prefixes":
      return {kind:"table", labels:["Path", "Fixed (%)", "On-policy (%)"],
        values:[[1,100,100*(1-p)], [2,0,100*p]],
        note:"Expected prefix visits: 1 = teacher path, 2 = student detour. The teacher labels both paths only if the student visits both."};
    case "token":
      return {kind:"line", labels:["Student probability", "Log ratio"],
        values:range(19).map(i=>[(i+1)/20,Math.log(p/((i+1)/20))]),
        note:"For a token sampled with probability 0.3, the advantage is ln(" + p + " / 0.3) = " + round(Math.log(p/.3)) + "."};
    case "ess": {
      const ess = (3+p)**2 / (3+p*p);
      return {kind:"bar", labels:["Trajectory", "Weight"], values:[[1,1],[2,1],[3,1],[4,p]],
        note:"Effective samples: " + round(ess) + " of 4. Learning-rate multiplier √(ESS/4) = " + round(Math.sqrt(ess/4)) + "."};
    }
    case "pass": {
      const success = q => 100*(1-(1-q)**p);
      const mix = (success(.1)+success(.9))/2;
      return {kind:"table", labels:["Attempts", "Uniform %", "Mixed %"], values:[[p,success(.5),mix]],
        note:"Same mean success per try. Dispersion costs " + round(success(.5)-mix) + " percentage points at this budget."};
    }
    case "failure":
      return {kind:"table",labels:["All fail %","Mixed %","All pass %"],
        values:[[100*(1-p)**12,100*(1-p**12-(1-p)**12),100*p**12]],
        note:"Twelve independent attempts. Only a mixed group provides binary reward contrast."};
    case "handoff":
      return {kind:"table",labels:["Agent","Stage 1","Stage 2"],values:[[1,2,9],[2,8,3]],
        note:"Fastest solo: 11 time units. Switching from agent 1 to 2 takes 2 + "+p+" + 3 = "+(5+p)+". "+(p<6?"Share the result.":p===6?"Tie.":"Stay solo.")};
    case "parallel":
      return {kind:"bar",labels:["Worker", "Steps"], values:[[1,6],[2,p],[3,3]],
        note:"With 2 coordinator steps: critical path = "+(2+Math.max(6,p))+" steps; total work = "+(11+p)+" steps."};
    case "curvature":
      return {kind:"line",labels:["Velocity u", "Loss"], values:range(61).map(i=>{
        const u=(i-30)/10;
        return [u,p*u*u-(u-1)**2];
      }),note:"Curvature = 2(γ − 1) = "+round(2*(p-1))+". "+(p>1?"Strictly convex in u.":"Unbounded below on the full real line.")};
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
