"use client";

import { Component, useEffect, useId, useRef, useState } from "react";
import { renderMathMarkdown } from "@/lib/math-markdown.mjs";
import { controls, demo } from "@/lib/study.mjs";
import { Scene, SceneControls } from "./StudyScene";
import css from "./StudyVisual.module.css";

class VisualBoundary extends Component {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  render() { return this.state.broken ? null : this.props.children; }
}

function Label({ text }) {
  return <span dangerouslySetInnerHTML={{ __html: renderMathMarkdown(text || "", true) }} />;
}

function Graph({ labels, values }) {
  const marker = useId().replace(/:/g, "");
  const levels = labels.map(() => 0);
  // Longest forward path. Back edges use the right margin for feedback.
  for (let i = 0; i < labels.length; i++) {
    for (const [a,b] of values) if (b === i && a < b) levels[b] = Math.max(levels[b], levels[a]+1);
  }
  const rows = Array.from({length: Math.max(...levels)+1}, (_, r) => levels.flatMap((l,i) => l === r ? [i] : []));
  const gutter = values.some(([a,b]) => a >= b) ? 28 : 0;
  const width = Math.max(274, ...rows.map(r => r.length * 72)) + gutter;
  const nodes = labels.map((label,i) => {
    const row = rows[levels[i]], slot = (width-gutter)/row.length;
    return { x: (row.indexOf(i)+.5)*slot, y: 28+levels[i]*92, w: Math.min(196, slot-6), label };
  });
  return <svg viewBox={`0 0 ${width} ${rows.length*92-33}`}>
    <defs><marker id={marker} viewBox="0 0 8 8" refX="8" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path fill="currentColor" d="M0 0L8 4L0 8Z" /></marker></defs>
    {values.map(([a,b],i) => {
      const u=nodes[a], v=nodes[b];
      const route = v.y > u.y ?
        `M${u.x} ${u.y+23} L${v.x} ${v.y-24}` :
        `M${u.x+u.w/2} ${u.y+8} H${width-8} V${v.y-8} H${v.x+v.w/2}`;
      return <path key={i} d={route} fill="none" stroke="currentColor" strokeWidth="1.5" markerEnd={`url(#${marker})`} />;
    })}
    {nodes.map(({label,x,y,w},i) => <foreignObject key={i} x={x-w/2} y={y-23} width={w} height="46">
      <div className={css.node}><Label text={label} /></div>
    </foreignObject>)}
  </svg>;
}

const fmt = x => Number(x.toPrecision(4));

function Plot({ kind, labels, values, shade, projection }) {
  const xs=values.map(pair=>pair[0]), ys=values.map(pair=>pair[1]);
  const geometry = kind === "geometry";
  const x0=Math.min(...xs), y0=Math.min(0,...ys);
  const dx=Math.max(...xs)-x0 || 1, dy=Math.max(0,...ys)-y0 || 1;
  const sx=geometry ? Math.min(236/dx,144/dy) : 236/dx, sy=geometry ? sx : 144/dy;
  const x = n => 49+(n-x0)*sx, y = n => 164-(n-y0)*sy;
  const points = data => data.map(([a,b])=>x(a)+","+y(b)).join(" ");
  return <>
    <Label text={labels[1]} />
    <svg viewBox="0 0 320 198" className={css.plot}>
      {[0,.5,1].map(t => <g key={t}>
        <path stroke="currentColor" opacity=".22" d={`M49 ${y(y0+t*dy)}H285`} />
        <text x="43" y={y(y0+t*dy)+4} textAnchor="end">{fmt(y0+t*dy)}</text>
        <text x={x(x0+t*dx)} y="185" textAnchor="middle">{fmt(x0+t*dx)}</text>
      </g>)}
      <path d={`M49 16V164M49 ${y(0)}H285`} stroke="currentColor" opacity=".6" />
      {shade != null && <polygon points={points([...values.filter(([a])=>a<=shade), [shade,0]])} fill="var(--accent)" opacity=".25" />}
      {kind === "bar" ? values.map(([a,b],i)=><rect key={i} x={x(a)-Math.min(11,70/values.length)} y={Math.min(y(b),y(0))} width={Math.min(22,140/values.length)} height={Math.abs(y(b)-y(0))} fill="var(--accent)"/>) :
        <>{kind !== "scatter" && <polyline fill="none" stroke="var(--accent)" strokeLinejoin="round" strokeWidth="2.2" points={points(values)}/>}
        {(!geometry && values.length <= 20 || kind === "scatter") && values.map(([a,b],i)=><circle key={i} cx={x(a)} cy={y(b)} r="3" fill="var(--accent)" />)}
        {projection && <polyline stroke="currentColor" strokeWidth="3" points={points(values.slice(2))} />}</>}
    </svg>
    <Label text={labels[0]} />
  </>;
}

function Diagram({ data, figure }) {
  const {kind, labels, values} = data;
  if (kind === "figure") return <img src={figure.image} alt={figure.caption} />;
  if (kind === "graph") return <Graph {...data} />;
  if (["matrix","heatmap","table"].includes(kind)) {
    const cells = values.flat(), low = Math.min(...cells), range = Math.max(...cells)-low || 1;
    const rows = data.rowLabels;
    // Some reports already store the row key (steps, sample size) in column one.
    const firstIsKey = rows?.length && values.every((row,i)=>String(row[0]) === rows[i]);
    return <table className={rows?.length ? css.labelled : undefined}>
      {labels.length > 0 && <thead><tr>
        {!!rows?.length && !firstIsKey && <td/>}
        {labels.map((l,i)=><th scope="col" key={i}><Label text={l}/></th>)}
      </tr></thead>}
      <tbody>{values.map((row,i)=><tr key={i}>
        {!!rows?.length && <th scope="row"><Label text={rows[i]}/></th>}
        {row.slice(firstIsKey ? 1 : 0).map((v,j)=>
        <td key={j} style={kind === "heatmap" ? {background: "color-mix(in srgb, var(--accent) "+(10+40*(v-low)/range)+"%, transparent)"} : undefined}>
          {data.note ? fmt(v) : v}
        </td>)}</tr>)}</tbody>
    </table>;
  }
  return <Plot {...data} />;
}

function Illustration({ visual, figure }) {
  const dialog = useRef(null);
  const [zoom,setZoom] = useState(false);
  const control = controls[visual.kind];
  const [param,setParam] = useState(control?.[4]);
  const [negative,setNegative] = useState(false);
  const data = control ? demo(visual.kind,param,negative) : visual;
  const [values,setValues] = useState(()=>visual.parameters?.map(p=>p.initial));
  const [step,setStep] = useState(0);
  const [playing,setPlaying] = useState(false);
  useEffect(()=>{
    if (!playing) return;
    const {low,high,step:delta} = visual.parameters[0];
    const frames = Math.min(120, Math.ceil((high-low)/delta));
    let frame = 0;
    const timer = setInterval(()=>{
      frame++;
      const position = Math.round(frame/frames*(high-low)/delta);
      setValues(previous=>[Math.min(high,low+position*delta),...previous.slice(1)]);
      if (frame>=frames) setPlaying(false);
    }, Math.min(600,4000/frames));
    return ()=>clearInterval(timer);
  },[playing,visual]);
  const scene = visual.kind === "scene";
  const diagram = scene ? <Scene {...{data,values,step}}/> : <Diagram data={data} figure={figure} />;
  const sliders = scene ? <SceneControls {...{data,values,setValues,step,setStep,playing,setPlaying}}/> : control && <>
    <label>{control[0]} · {param}
      <input type="range" min={control[1]} max={control[2]} step={control[3]} value={param} onChange={e=>setParam(Number(e.target.value))} />
    </label>
    {visual.kind === "ppo" && <label><input type="checkbox" checked={negative} onChange={e=>setNegative(e.target.checked)} /> Negative advantage</label>}
    <div>{data.note}</div>
  </>;
  return <figure className={css.visual}>
    <div className={css.heading}>
      {visual.kind === "figure" ? "Original figure" : visual.measured ? "Reported results" : "Illustration"}
      <button type="button" onClick={()=>dialog.current.showModal()}>Enlarge ↗</button>
    </div>
    <div className={css.canvas} onClick={()=>dialog.current.showModal()}>{diagram}</div>
    {sliders}
    <figcaption><Label text={visual.caption} /> {visual.reference}</figcaption>
    <dialog ref={dialog} onClose={()=>setZoom(false)} aria-label="Enlarged illustration">
      <button type="button" onClick={()=>dialog.current.close()}>Close ×</button>
      <button type="button" onClick={()=>setZoom(!zoom)}>{zoom ? "Fit to screen" : "Zoom in +"}</button>
      <div className={css.canvas} data-zoom={zoom}>{diagram}</div>
      {sliders}
      <Label text={visual.caption} />
    </dialog>
  </figure>;
}

export default function StudyVisual({visual,figure}) {
  if (!visual && !figure) return null;
  const original = figure && /^data:image\/(png|jpeg);base64,/.test(figure.image) &&
    /^https:\/\/arxiv\.org\/html\//.test(figure.source) && /^https:\/\/creativecommons\.org\//.test(figure.license);
  return <VisualBoundary>
    {visual && (visual.kind !== "figure" || original) && <Illustration key={visual.kind} visual={visual} figure={figure} />}
    {original && <details className={css.source}>
      <summary>Original caption and source</summary>
      {visual?.kind !== "figure" && <Illustration visual={{kind:"figure", caption:figure.caption}} figure={figure}/>}
      {visual?.kind === "figure" && <Label text={figure.caption} />}
      <p><a href={figure.source}>Paper on arXiv ↗</a> · <a href={figure.license}>Creative Commons ↗</a></p>
    </details>}
  </VisualBoundary>;
}
