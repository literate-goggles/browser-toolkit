import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { expression, sample } from "../lib/scene.mjs";

const examples = JSON.parse(readFileSync(new URL("../../api/resources/rewind/illustrations.json",import.meta.url)));
const values = (id, ...params) => examples[id].readouts.map(r=>expression(r.formula,params,0)());
const near = (a,b) => assert.ok(Math.abs(a-b)<1e-10, a+" != "+b);

test("Rewind experiments match worked examples",()=>{
  const [mean,mixed,gap] = values("2609.22547",2,.4);
  near(mean,.75); near(mixed,.59); near(gap,.16);
  near(values("2609.22547",1,.3)[2],0);
  near(values("2603.06859",10)[2],.05);
  near(values("2611.08615",2)[1],Math.sqrt(3));
  near(values("2603.22430",.4,.8)[2],1.088);
  near(values("2601.07349",0)[1],0);
});

test("no arbitrary code or line through singularities",()=>{
  assert.ok(Number.isNaN(expression("constructor",[],0)(1)));
  assert.equal(sample(expression("1 x /",[],0),[-1,1,-1e5,1e5]).length,2);
});

test("all Rewind scenes have finite readouts at the limits of their controls",()=>{
  for (const data of Object.values(examples).filter(d=>d.kind==="scene")) {
    for(const key of ["initial","low","high"]) for(let s=0;s<Math.max(1,data.steps.length);s++){
      const params = data.parameters.map(p=>p[key]);
      for(const row of data.readouts) assert.ok(Number.isFinite(expression(row.formula,params,s)()));
      for(const layer of data.layers) for(const coord of layer.coords) {
        assert.ok(Number.isFinite(expression(coord,params,s)((data.bounds[0]+data.bounds[1])/2)));
      }
    }
  }
});
