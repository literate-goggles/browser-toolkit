import { useId } from "react";
import { expression, sample } from "@/lib/scene.mjs";
import css from "./StudyVisual.module.css";

const color = { primary: "var(--accent)", secondary: "var(--contrast)", neutral: "var(--ink)" };
const fmt = x => Number.isFinite(x) ? Number(x.toPrecision(4)) : "—";

export function Scene({ data, values, step }) {
  const id = useId().replace(/:/g, "");
  const { bounds, axes, layers } = data;
  const [left,right,low,high] = bounds;
  const grid = axes.length > 0;
  const width = grid ? 256 : 296;
  const height = grid ? 164 : Math.min(325,width*(high-low)/(right-left));
  const dx = grid ? width : Math.min(width,height*(right-left)/(high-low));
  const start = grid ? 43 : (320-dx)/2;
  const x = n => start + (n-left)*dx/(right-left);
  const y = n => 16 + (high-n)*height/(high-low);
  const active = layers.filter(l => l.stage <= step);
  const categorical = active.some(l=>l.mark === "bar");
  const legend = active.filter(l => l.label && !["node","point","bar"].includes(l.mark));
  const evaluate = str => expression(str, values, step);
  const clampedZero = y(Math.min(high,Math.max(low,0)));

  function draw({ mark, coords, label, color: tone }, i) {
    const ink = color[tone];
    if (mark === "curve" || mark === "area") {
      const runs = sample(evaluate(coords[0]),bounds);
      return <g key={i} clipPath={"url(#"+id+")"}>{runs.map((run,j) => {
        const points = run.map(([a,b]) => x(a)+","+y(b)).join(" ");
        return mark === "area"
          ? <polygon key={j} points={x(run[0][0])+","+clampedZero+" "+points+" "+x(run.at(-1)[0])+","+clampedZero} fill={ink} opacity=".2"/>
          : <polyline key={j} points={points} fill="none" stroke={ink} strokeWidth="2" strokeLinejoin="round"/>;
      })}</g>;
    }
    const numbers = coords.map(str => evaluate(str)());
    if (!numbers.every(Number.isFinite)) return null;
    const [a,b,c,d] = numbers, u=x(a), v=y(b);
    if (mark === "arrow" || mark === "segment") {
      if (a === c && b === d) return null;
      return <line key={i} x1={u} y1={v} x2={x(c)} y2={y(d)} stroke={ink}
        strokeWidth={mark === "arrow" ? 2.4 : 1.5} clipPath={"url(#"+id+")"}
        markerEnd={mark === "arrow" ? "url(#"+id+tone+")" : undefined}/>;
    }
    if (a<left || a>right || b<low || b>high) return null;
    const w = Math.min(126,Math.max(24,7*label.length+10));
    return <g key={i} transform={"translate("+u+" "+v+")"} fill={ink}>
      {mark === "node" ? <>
        <rect x={-w/2} y="-12" width={w} height="24" rx="6" fill="var(--surface)" stroke={ink}/>
        <text y="4" textAnchor="middle">{label}</text>
      </> : mark === "bar" ? <>
        <rect x="-10" width="20" y={Math.min(0,clampedZero-v)} height={Math.abs(clampedZero-v)} rx="2"/>
        <text y={height+35-v} textAnchor="middle">{label}</text>
      </> : <>
        <circle r="4" stroke="var(--surface)" strokeWidth="1.25"/>
        <text textAnchor={u>245?"end":"start"} x={u>245?-6:6} y={v<30?15:-6}
          stroke="var(--surface)" strokeWidth="3" paintOrder="stroke">{label}</text>
      </>}
    </g>;
  }
  return <div className={css.scene}>
    {axes[1]}
    <svg viewBox={"0 0 320 "+(height+(grid?42:32))}>
      <defs>
        <clipPath id={id}><rect x={start-1} y="15" width={dx+2} height={height+2}/></clipPath>
        {Object.entries(color).map(([name,fill]) =>
          <marker key={name} id={id+name} viewBox="0 0 8 8" refX="8" refY="4" markerWidth="5" markerHeight="5" orient="auto">
            <path fill={fill} d="M0 0L8 4L0 8Z"/>
          </marker>)}
      </defs>
      {grid && [0,.5,1].map(t => <g key={t} fill="currentColor">
        <path stroke="currentColor" opacity=".23" d={"M43 "+(16+height*(1-t))+"h256"}/>
        <text x="38" textAnchor="end" y={20+height*(1-t)}>{fmt(low+t*(high-low))}</text>
        {!categorical && <text x={start+dx*t} textAnchor="middle" y={height+35}>{fmt(left+t*(right-left))}</text>}
      </g>)}
      {active.map(draw)}
    </svg>
    {axes[0]}
    <div className={css.legend}>{legend.map((l,i) =>
      <span key={i} style={{color:color[l.color]}}>{l.label}</span>)}</div>
  </div>;
}

export function SceneControls({data,values,setValues,step,setStep,playing,setPlaying}) {
  const {parameters,steps,readouts} = data;
  return <>
    {steps.length>0 && <p>{steps[step]}</p>}
    {readouts.length>0 && <div className={css.readouts}>{readouts.map(({label,formula},i)=>
      <span key={i}>{label} <b>{fmt(expression(formula,values,step)())}</b></span>)}</div>}
    {parameters.map(({label,low,high,step:delta},i)=>
      <label key={i}>{label} · {fmt(values[i])}
        <input type="range" min={low} max={high} step={delta} value={values[i]}
          onChange={event=>{setPlaying(false); setValues(values.with(i,Number(event.target.value)));}}/>
      </label>)}
    <div className={css.actions}>
      {parameters.length>0 && <button type="button" onClick={()=>setPlaying(!playing)}>{playing?"Pause":"▶ Play"}</button>}
      {steps.length>1 && <>
        <button type="button" disabled={!step} onClick={()=>setStep(step-1)}>Back</button>
        <span>{step+1}/{steps.length}</span>
        <button type="button" disabled={step===steps.length-1} onClick={()=>setStep(step+1)}>Next</button>
      </>}
      {(steps.length>1 || parameters.length>0) && <button type="button" onClick={()=>{
        setPlaying(false); setValues(parameters.map(p=>p.initial)); setStep(0);
      }}>Reset</button>}
    </div>
  </>;
}
