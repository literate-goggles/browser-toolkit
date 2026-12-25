"use client";

import { useEffect, useState } from "react";
import styles from "./spending.module.css";

const format = new Intl.NumberFormat("en-US");
const dateLabel = (iso, options) => new Date(iso + "T12:00:00Z")
  .toLocaleDateString("en-US", { ...options, timeZone: "UTC" });
const money = (nanos) => {
  const dollars = nanos / 1e9;
  if (dollars > 0 && dollars < 0.0001) return "<$0.0001";
  return "$" + dollars.toFixed(dollars > 0 && dollars < 0.01 ? 4 : 2);
};

function group(rows, field) {
  const groups = new Map();
  for (const row of rows) {
    const name = field ? row[field] : "total";
    const totals = groups.get(name) || { name, calls: 0, nanos: 0, unpriced: 0,
      inputs: 0, outputs: 0, reasoning: 0, audio: 0, cached: 0, batchCalls: 0 };
    for (const key of ["calls", "nanos", "unpriced", "inputs", "outputs", "reasoning", "audio", "cached"]) {
      totals[key] += row[key];
    }
    if (row.batch) totals.batchCalls += row.calls;
    groups.set(name, totals);
  }
  return [...groups.values()].sort((a, b) => b.nanos - a.nanos);
}

function price(row) {
  return row && row.unpriced === row.calls ? "Unpriced" : money(row?.nanos || 0);
}

function Breakdown({ title, rows, field, total }) {
  return (
    <section className={styles.card}>
      <h2>{title}</h2>
      {group(rows, field).map((row) => (
        <details key={row.name} className={styles.item}>
          <summary>
            <span>{field === "feature" ? row.name.replace("math/", "Math · ").replaceAll(/[-_]/g, " ").replace("ielts", "IELTS").replace(/^./, c => c.toUpperCase()) : row.name}</span>
            <strong>{price(row)}</strong>
            <div className={styles.track}><div style={{ width: (total ? row.nanos / total * 100 : 0) + "%" }} /></div>
          </summary>
          <p>{row.calls} calls · {row.batchCalls} batch · {row.unpriced} unpriced</p>
          <p>{format.format(row.inputs)} input tokens ({format.format(row.cached)} cached) · {format.format(row.outputs)} output ({format.format(row.reasoning)} reasoning)</p>
          {row.audio > 0 && <p>{format.format(row.audio)} audio tokens included</p>}
        </details>
      ))}
    </section>
  );
}

function Report({ data, onMonth }) {
  const { rows, today, month, timezone, firstRecorded } = data;
  const [selected, setSelected] = useState("");
  const daily = group(rows, "day");
  const [total] = group(rows);
  const current = month === today.slice(0, 7);
  const days = new Date(Date.UTC(+month.slice(0, 4), +month.slice(5), 0)).getUTCDate();
  const shown = selected ? rows.filter(row => row.day === selected) : rows;
  const [subtotal] = group(shown);
  function shift(delta) {
    const d = new Date(month + "-01T00:00:00Z");
    d.setUTCMonth(d.getUTCMonth() + delta);
    onMonth(d.toISOString().slice(0, 7));
  }

  return <>
    <div className={styles.controls}>
      <button disabled={!firstRecorded || month <= firstRecorded.slice(0, 7)} onClick={() => shift(-1)} aria-label="Previous month">←</button>
      <h2>{dateLabel(month + "-01", { month: "long", year: "numeric" })}</h2>
      <button disabled={current} onClick={() => shift(1)} aria-label="Next month">→</button>
    </div>
    <section className={styles.hero}>
      <div><small>{current ? "Month to date" : "Month total"}</small><strong>{price(total)}</strong></div>
      {current && <div><small>Today</small><strong>{price(daily.find(row => row.name === today))}</strong></div>}
      <div><small>Calls</small><strong>{total?.calls || 0}</strong></div>
    </section>
    {total?.unpriced > 0 && <p role="status">{total.unpriced} calls excluded from costs because usage or pricing was unavailable.</p>}
    {rows.length ? <>
      <section className={styles.card}>
        <div className={styles.heading}>
          <h2>{selected ? dateLabel(selected, { month: "short", day: "numeric" }) + " · " + price(subtotal) : "Daily cost"}</h2>
          <select aria-label="Filter by day" value={selected} onChange={(event) => setSelected(event.target.value)}>
            <option value="">Full month</option>
            {daily.map(item => item.name).sort().reverse().map(day =>
              <option key={day} value={day}>{dateLabel(day, { month: "short", day: "numeric" })}</option>
            )}
          </select>
        </div>
        <div className={styles.chart}>
          {Array.from({ length: days }, (_, i) => {
            const day = month + "-" + String(i + 1).padStart(2, "0");
            const row = daily.find(item => item.name === day);
            const label = day + (row ? " · " + price(row) : " · No calls");
            return <button key={day} disabled={!row} aria-label={label} title={label}
              aria-pressed={selected === day} onClick={() => setSelected(selected === day ? "" : day)}>
              <span style={{ height: Math.max(4, (row?.nanos || 0) / (daily[0].nanos || 1) * 100) + "%" }} />
              {i % 7 === 0 && <small>{i + 1}</small>}
            </button>;
          })}
        </div>
        <p>Tap a bar to see that day's breakdown.</p>
      </section>
      <div className={styles.columns}>
        <Breakdown title="By model" field="model" rows={shown} total={subtotal.nanos} />
        <Breakdown title="By feature" field="feature" rows={shown} total={subtotal.nanos} />
      </div>
    </> : <section className={styles.card}><h2>No recorded calls yet</h2><p>Costs appear when Daily receives usage from OpenAI. Earlier calls cannot be reconstructed.</p></section>}
    <footer>Estimated USD before credits, using recorded tokens and list prices including Batch discounts. Daily and its IELTS tools only, not other apps sharing the key. {timezone}{firstRecorded && " · First recorded call " + firstRecorded}.</footer>
  </>;
}

export default function SpendingPage() {
  const [data, setData] = useState(null);
  const [month, setMonth] = useState("");
  const [error, setError] = useState(false);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(false);
    fetch("/api/daily/spending" + (month ? "?month=" + month : ""), {
      cache: "no-store", signal: controller.signal,
    }).then(response => {
      if (!response.ok) throw new Error();
      return response.json();
    }).then(setData).catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [month, refresh]);

  return <main className={styles.page}>
    <div className={styles.wrap}>
      <div className={styles.heading}>
        <a href="/">← Daily</a>
        <button onClick={() => setRefresh(refresh + 1)}>Refresh</button>
      </div>
      <h1>AI spending</h1>
      {error ? <p role="alert">Could not load spending. Please refresh.</p> :
        data ? <Report key={data.month} data={data} onMonth={setMonth} /> : <p role="status">Loading usage…</p>}
    </div>
  </main>;
}
