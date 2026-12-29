import test from "node:test";
import assert from "node:assert/strict";
import { demo } from "../lib/study.mjs";

test("group-relative advantages have mean zero and population variance one", () => {
  const values = demo("grpo", 2).values.map(row=>row[1]);
  assert.ok(Math.abs(values.reduce((a,b)=>a+b)) < 1e-10);
  assert.ok(Math.abs(values.reduce((a,b)=>a+b*b,0)/4-1) < 1e-10);
});

test("clipping is one-sided and depends on advantage sign", () => {
  assert.deepEqual(demo("ppo", .2).values.at(-1), [2,1.2]);
  assert.deepEqual(demo("ppo", .2, true).values[0], [0,-.8]);
  assert.deepEqual(demo("ppo", .2, true).values.at(-1), [2,-2]);
});

test("Bayes, integral, projection and descent", () => {
  assert.match(demo("conditional", .1).note, /≈ 0.5$/);
  assert.match(demo("integration", 2).note, /2.667$/);
  const [x,y] = demo("projection",45).values[2];
  assert.ok(Math.abs(x-2.5) < 1e-10 && Math.abs(y-2.5) < 1e-10);
  assert.deepEqual(demo("descent",.5).values[2], [2,.5]);
});
