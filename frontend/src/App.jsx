import React, { useEffect, useState } from "react";
import { api } from "./api.js";

const CONF = { high: "bg-teal-100 text-teal-800", medium: "bg-amber-100 text-amber-800", low: "bg-red-100 text-red-800", unknown: "bg-slate-200 text-slate-600" };
const Conf = ({ v }) => <span className={`text-xs font-medium px-2 py-0.5 rounded ${CONF[v] || CONF.unknown}`}>Confidence: {v || "unknown"}</span>;
const MODE = {
  ai: ["bg-teal-100 text-teal-800", "Real AI analysis"],
  mock: ["bg-red-100 text-red-800", "MOCK analysis (no AI key): keyword guess only"],
  demo: ["bg-slate-200 text-slate-600", "Fictional demo data"],
};
const Mode = ({ v }) => { const [cls, label] = MODE[v] || MODE.ai; return <span className={`text-xs font-medium px-2 py-0.5 rounded ${cls}`}>{label}</span>; };
const Demo = () => <span className="text-xs border border-slate-400 text-slate-500 px-1.5 rounded" title="Fictional demo data">demo</span>;
const Btn = ({ children, primary, ...p }) => (
  <button {...p} className={`text-sm px-3 py-1.5 rounded border focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:opacity-50 ${primary ? "bg-ink text-white border-ink" : "bg-white border-line hover:bg-slate-50"}`} {...p}>{children}</button>
);
const Err = ({ msg }) => msg ? <p role="alert" className="text-sm bg-red-50 border border-red-200 text-red-800 rounded px-3 py-2 my-3">{msg}</p> : null;

function useLoad(fn, deps = []) {
  const [s, set] = useState({ data: null, error: "", loading: true });
  const reload = () => { set(p => ({ ...p, loading: true })); fn().then(d => set({ data: d, error: "", loading: false })).catch(e => set({ data: null, error: e.message, loading: false })); };
  useEffect(reload, deps);
  return [s, reload];
}

/* ---------- TODAY ---------- */
function Today({ open }) {
  const [all, setAll] = useState(false);
  const [s, reload] = useLoad(() => api(`/api/actions/today?mode=${all ? "all" : "today"}&limit=5`), [all]);
  const [err, setErr] = useState("");
  const setStatus = async (id, status) => { try { await api(`/api/actions/${id}`, { method: "PATCH", body: { status } }); reload(); } catch (e) { setErr(e.message); } };
  const seed = async () => { try { await api("/api/demo/seed", { method: "POST" }); reload(); } catch (e) { setErr(e.message); } };
  const d = s.data;
  return (
    <div>
      <div className="flex items-end justify-between flex-wrap gap-3 mb-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">{all ? `All ${d?.total ?? ""} opportunities, ranked by fit` : d ? `${d.items.length} thing${d.items.length === 1 ? "" : "s"} worth acting on today` : "Today"}</h1>
          {!all && d && <p className="text-slate-600 mt-1">{d.qualified} of {d.total} companies passed the actionability gates{d.qualified > d.items.length ? `; showing the top ${d.items.length}` : ""}. Scores are prioritisation heuristics, not facts.</p>}
          {all && <p className="text-slate-600 mt-1">This is the long list from before the requirement change. Fit alone doesn't say what to do today.</p>}
        </div>
        <label className="text-sm flex items-center gap-2 cursor-pointer"><input type="checkbox" checked={all} onChange={e => setAll(e.target.checked)} /> Show every opportunity (before)</label>
      </div>
      <Err msg={s.error || err} />
      {s.loading && !d && <p className="text-slate-500">Loading…</p>}
      {d && d.total === 0 && <div className="border border-dashed border-line rounded p-8 text-center"><p className="mb-3">No companies yet. Load the fictional demo set or analyze a real website.</p><Btn primary onClick={seed}>Load demo data</Btn></div>}
      {d && !all && d.items.length === 0 && d.total > 0 && <p className="border border-line rounded p-6 bg-white">Nothing needs action today. That's a valid answer: no company has both a strong fit and a fresh trigger.</p>}
      <ol className="divide-y divide-line border-y border-line bg-white">
        {d?.items.map((it, i) => all ? (
          <li key={it.company.id} className="p-4 flex items-center gap-4">
            <span className="w-8 text-slate-400 tabular-nums">{i + 1}</span>
            <button className="font-semibold hover:underline text-left flex-1" onClick={() => open(it.company.id)}>{it.company.name} {it.company.is_demo && <Demo />}</button>
            <span className="text-sm text-slate-600 hidden sm:block">{it.priority ? `Action priority ${it.priority}` : it.why_not}</span>
            <span className="tabular-nums font-semibold w-12 text-right">{it.opportunity}</span>
          </li>
        ) : (
          <li key={it.company.id} className="p-5 grid sm:grid-cols-[4rem_1fr] gap-4">
            <div><div className="text-4xl font-bold tabular-nums leading-none">{i + 1}</div><div className="text-xs text-slate-500 mt-2">priority {it.priority}</div></div>
            <div>
              <div className="flex items-center gap-3 flex-wrap"><h2 className="text-xl font-semibold">{it.company.name}</h2>{it.company.is_demo && <Demo />}<Conf v={it.confidence} /></div>
              <p className="mt-2 text-slate-700">{it.why_it_matters}</p>
              <p className="mt-2 bg-signalbg text-signal rounded px-3 py-2 text-sm"><b>Why now:</b> {it.why_now}</p>
              <p className="mt-2 text-sm"><b>Approach:</b> {it.person} <span className="text-slate-500">— {it.person_reason}</span></p>
              <p className="mt-1 text-sm"><b>Suggested action:</b> {it.recommended_action}</p>
              <p className="mt-2 text-xs text-slate-500">Opportunity {it.opportunity} × 0.40 = {it.priority_parts.opportunity} · trigger {it.priority_parts.trigger} · urgency {it.priority_parts.urgency} · confidence {it.priority_parts.confidence}</p>
              <div className="mt-3 flex gap-2 flex-wrap">
                <Btn primary onClick={() => open(it.company.id, true)}>Draft outreach</Btn><Btn onClick={() => open(it.company.id)}>View company</Btn>
                <Btn onClick={() => setStatus(it.company.id, "done")}>Done</Btn><Btn onClick={() => setStatus(it.company.id, "snoozed")}>Snooze</Btn><Btn onClick={() => setStatus(it.company.id, "dismissed")}>Not relevant</Btn>
              </div>
            </div>
          </li>
        ))}
      </ol>
      {d && !all && d.excluded?.length > 0 && (
        <details className="mt-6 text-sm"><summary className="cursor-pointer text-slate-600">Why {d.excluded.length} companies aren't on today's list</summary>
          <ul className="mt-2 space-y-1">{d.excluded.map(e => <li key={e.name}><b>{e.name}</b>: {e.why_not} {e.status !== "open" && <button className="underline ml-1" onClick={() => setStatus(e.id, "open")}>Restore</button>}</li>)}</ul></details>)}
    </div>
  );
}

/* ---------- ASK AI ---------- */
const EXAMPLES = ["What does this company do?", "Why is it a good opportunity?", "What should the sales team do next?", "What information is missing?"];
function Ask({ id }) {
  const [q, setQ] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState(""); const [chat, setChat] = useState([]);
  const send = async (text) => {
    if (text.trim().length < 3) return;
    setBusy(true); setErr("");
    try { const r = await api(`/api/companies/${id}/ask`, { method: "POST", body: { question: text } }); setChat(c => [{ q: text, ...r }, ...c]); setQ(""); }
    catch (e) { setErr(e.message); }
    setBusy(false);
  };
  return (
    <section><h2 className="text-xl font-semibold mb-1">Ask AI about this company</h2>
      <p className="text-sm text-slate-600 mb-3">Answers use only the research saved for this company. If something wasn't found, it will say so.</p>
      <div className="flex gap-2 flex-wrap mb-2">{EXAMPLES.map(x => <Btn key={x} disabled={busy} onClick={() => send(x)}>{x}</Btn>)}</div>
      <form onSubmit={e => { e.preventDefault(); send(q); }} className="flex gap-2 flex-wrap">
        <input className="border border-line rounded px-3 py-2 flex-1 min-w-[16rem] bg-white" maxLength={500} placeholder="Type a question…" value={q} onChange={e => setQ(e.target.value)} aria-label="Question" />
        <Btn primary disabled={busy || q.trim().length < 3}>{busy ? "Thinking…" : "Ask"}</Btn></form>
      <Err msg={err} />
      <div className="mt-3 space-y-3">{chat.map((m, i) => (
        <div key={i} className="bg-white border border-line rounded p-4">
          <p className="text-sm font-semibold">Q: {m.q}</p>
          <p className="mt-2 whitespace-pre-wrap">{m.answer}</p>
          <p className="text-xs text-slate-500 mt-2">{m.mode === "ai" ? "AI answer from saved research" : "Not an AI answer (no AI key set)"}{m.sources?.length ? ` · ${m.sources.length} source page(s)` : ""}</p>
        </div>))}</div>
    </section>
  );
}

/* ---------- COMPANY DETAIL ---------- */
function Company({ id, draft, back }) {
  const [s, reload] = useLoad(() => api(`/api/companies/${id}`), [id]);
  const [msg, setMsg] = useState(null); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const [contact, setContact] = useState("");
  const [checking, setChecking] = useState(false);
  const recheck = async () => { setChecking(true); setErr(""); try { await api(`/api/companies/${id}/research`, { method: "POST" }); reload(); } catch (e) { setErr(e.message); } setChecking(false); };
  const gen = async () => { setBusy(true); setErr(""); try { setMsg(await api(`/api/companies/${id}/outreach`, { method: "POST", body: { contact_id: contact ? +contact : null } })); reload(); } catch (e) { setErr(e.message); } setBusy(false); };
  useEffect(() => { if (draft && s.data && !msg) gen(); }, [s.data && s.data.id]);
  const c = s.data; if (!c) return <div><Btn onClick={back}>Back</Btn><Err msg={s.error} />{s.loading && <p className="mt-4 text-slate-500">Loading…</p>}</div>;
  const a = c.analysis || {}; const real = c.triggers.filter(t => !t.is_noise); const noise = c.triggers.filter(t => t.is_noise);
  const List = ({ title, items }) => items?.length ? <div><h4 className="font-semibold text-sm mb-1">{title}</h4><ul className="list-disc ml-5 text-sm space-y-0.5">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></div> : null;
  return (
    <div className="space-y-8">
      <Btn onClick={back}>Back</Btn>
      <div>
        <div className="flex items-center gap-3 flex-wrap"><h1 className="text-3xl font-bold">{c.name}</h1><Mode v={c.analysis_mode} /><Conf v={c.confidence} /></div>
        <p className="text-slate-600 mt-1">{[c.industry, c.business_model, c.location, c.employee_count && `${c.employee_count} employees`].filter(Boolean).join(", ")}</p>
        <p className="mt-3 max-w-prose">{c.description || "Not found"}</p>
        {!c.is_demo && <div className="mt-3"><Btn disabled={checking} onClick={recheck}>{checking ? "Re-checking…" : "Re-check now (new snapshot)"}</Btn>
          <span className="text-sm text-slate-500 ml-2">{c.snapshots.length} snapshot(s). Changes appear once a later check finds something different.</span></div>}
      </div>
      {(c.missing_info?.length > 0 || c.warnings?.length > 0) && !c.is_demo && <div className="rounded border border-amber-300 bg-amber-50 p-4 text-sm">
        <b>Check before you rely on this</b>
        {c.missing_info?.length > 0 && <><p className="mt-2 font-medium">Not found on the website:</p><ul className="list-disc ml-5">{c.missing_info.map((x, i) => <li key={i}>{x}</li>)}</ul></>}
        {c.warnings?.length > 0 && <><p className="mt-2 font-medium">AI claims removed because the pages did not support them:</p><ul className="list-disc ml-5">{c.warnings.map((x, i) => <li key={i}>{x}</li>)}</ul></>}</div>}

      {c.verdict && <div className={`rounded border p-4 ${c.verdict.verdict === "ACT" ? "bg-signalbg border-amber-300" : "bg-white border-line"}`}>
        <b>{c.verdict.verdict === "ACT" ? "Action recommended" : c.verdict.verdict === "WATCH" ? "Watch" : "Nothing to act on"}</b>
        <p className="text-sm mt-1">{c.verdict.reason}</p><p className="text-sm mt-1">{c.verdict.recommended_action}</p></div>}

      <section><h2 className="text-xl font-semibold mb-3">Opportunity score: {c.opportunity?.total ?? "n/a"} / 100</h2>
        <p className="text-sm text-slate-600 mb-3">The AI rates each factor on a fixed scale with a reason; the weighted total is calculated in code.</p>
        <div className="space-y-3">{c.opportunity && Object.values(c.opportunity.components).map(k => (
          <div key={k.label}><div className="flex justify-between text-sm"><b>{k.label}</b><span className="tabular-nums">{k.points} / {k.max}</span></div>
            <div className="h-2 bg-slate-200 rounded"><div className="h-2 bg-ink rounded" style={{ width: `${(k.points / k.max) * 100}%` }} /></div>
            <p className="text-sm text-slate-600 mt-1">{k.reason}</p></div>))}</div></section>

      <Ask id={c.id} />

      <section className="grid sm:grid-cols-2 gap-6"><List title="Products" items={a.products} /><List title="Growth signals" items={a.growth_signals} />
        <List title="Hiring signals" items={a.hiring_signals} /><List title="Technology signals" items={a.technology_signals} />
        <List title="Recent events" items={a.recent_events?.map(e => e.text)} /><List title="Potential opportunities" items={a.potential_opportunities} /></section>

      <section><h2 className="text-xl font-semibold mb-3">Who to approach</h2>
        <ul className="space-y-2">{c.contacts.map((p, i) => <li key={p.id} className="bg-white border border-line rounded p-3"><b>{p.name || p.persona}</b>{p.name && ` (${p.persona})`} {i === 0 && <span className="text-xs bg-teal-100 text-teal-800 px-1.5 rounded ml-1">Recommended</span>}
          <p className="text-sm text-slate-600">{p.reasoning}</p><p className="text-xs text-slate-500 mt-1">Source: {p.source}</p></li>)}</ul></section>

      <section><h2 className="text-xl font-semibold mb-3">Outreach</h2>
        <div className="flex gap-2 flex-wrap items-center"><select className="border border-line rounded px-2 py-1.5 text-sm bg-white" value={contact} onChange={e => setContact(e.target.value)} aria-label="Contact">
          <option value="">Best-fit contact</option>{c.contacts.map(p => <option key={p.id} value={p.id}>{p.name || p.persona}</option>)}</select>
          <Btn primary disabled={busy} onClick={gen}>{busy ? "Writing…" : "Draft outreach"}</Btn></div><Err msg={err} />
        {msg && <div className="mt-3 bg-white border border-line rounded p-4"><p className="whitespace-pre-wrap">{msg.message}</p>
          <p className="text-xs text-slate-500 mt-3">To: {msg.to}. Based only on: {msg.context_used.facts.join("; ") || "no verified facts"}</p>
          <Btn onClick={() => navigator.clipboard.writeText(msg.message)}>Copy</Btn></div>}</section>

      <section><h2 className="text-xl font-semibold mb-3">What changed</h2>
        {real.length === 0 && <p className="text-sm text-slate-600">No meaningful changes recorded.</p>}
        <ul className="space-y-2">{real.map(t => <li key={t.id} className="bg-white border border-line rounded p-3 text-sm"><b>{t.importance.toUpperCase()}</b>: {t.description} <span className="text-slate-500">({t.old_value} → {t.new_value})</span>
          <p className="text-slate-600">{t.recommended_action}</p></li>)}</ul>
        {noise.length > 0 && <details className="mt-3 text-sm text-slate-600"><summary className="cursor-pointer">{noise.length} change(s) filtered out as noise</summary><ul className="mt-1 ml-5 list-disc">{noise.map(t => <li key={t.id}>{t.description}</li>)}</ul></details>}
        <table className="mt-4 text-sm w-full bg-white border border-line"><thead className="text-left bg-slate-50"><tr><th className="p-2">Snapshot</th><th>Employees</th><th>Open roles</th><th>Products</th></tr></thead>
          <tbody>{c.snapshots.map((x, i) => <tr key={i} className="border-t border-line"><td className="p-2">{x.taken_at.slice(0, 10)}</td><td>{x.employee_count ?? "Unknown"}</td><td>{x.open_jobs ?? "Unknown"}</td><td>{x.product_count}</td></tr>)}</tbody></table></section>

      <section><h2 className="text-xl font-semibold mb-3">Sources and reliability</h2>
        {c.conflicts.map(k => <div key={k.field} className="bg-amber-50 border border-amber-300 rounded p-3 text-sm mb-3">
          <b>Conflicting data: {k.field.replace("_", " ")}.</b> Selected <b>{k.selected}</b> ({k.selected_source}); confidence {k.confidence}.
          <p>{k.reason} {k.note}</p><ul className="ml-5 list-disc mt-1">{k.candidates.map(x => <li key={x.source}>{x.source}: {x.value}</li>)}</ul></div>)}
        <ul className="text-sm space-y-1">{c.sources.map((x, i) => <li key={i}><b>{x.name}</b> ({x.type}, reliability {x.reliability}) <span className="text-slate-500">{x.url}</span></li>)}</ul></section>
    </div>
  );
}

/* ---------- COMPANIES ---------- */
const SAMPLE = ["https://www.freshworks.com", "https://www.postman.com", "https://www.browserstack.com", "https://www.chargebee.com", "https://www.whatfix.com", "https://www.clevertap.com",
  "https://www.darwinbox.com", "https://www.mindtickle.com", "https://yellow.ai", "https://www.observe.ai", "https://www.sarvam.ai", "https://www.gupshup.io"];
function Companies({ open }) {
  const [q, setQ] = useState(""); const [url, setUrl] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const [s, reload] = useLoad(() => api(`/api/companies?q=${encodeURIComponent(q)}`), [q]);
  const [batch, setBatch] = useState(""); const [log, setLog] = useState([]); const [running, setRunning] = useState(false);
  const runBatch = async () => {
    const urls = batch.split("\n").map(x => x.trim()).filter(Boolean); setRunning(true); setLog([]);
    for (const u of urls) {
      setLog(l => [...l, { u, state: "working" }]);
      let r; try { const c = await api("/api/companies/analyze", { method: "POST", body: { website: u } }); r = { u, state: "ok", text: `${c.name}: score ${c.opportunity?.total}` }; }
      catch (e) { r = { u, state: "failed", text: e.message }; }
      setLog(l => [...l.slice(0, -1), r]);
    }
    setRunning(false); reload();
  };
  const analyze = async e => { e.preventDefault(); setBusy(true); setErr(""); try { const c = await api("/api/companies/analyze", { method: "POST", body: { website: url } }); open(c.id); } catch (x) { setErr(x.message); } setBusy(false); };
  return (
    <div>
      <h1 className="text-3xl font-bold mb-4">Companies</h1>
      <form onSubmit={analyze} className="flex gap-2 flex-wrap"><input className="border border-line rounded px-3 py-2 flex-1 min-w-[16rem] bg-white" placeholder="Company website, e.g. https://example.com" value={url} onChange={e => setUrl(e.target.value)} aria-label="Company website" />
        <Btn primary disabled={busy || !url}>{busy ? "Researching… (up to a minute)" : "Analyze company"}</Btn></form><Err msg={err} />
      <details className="mt-4 text-sm"><summary className="cursor-pointer text-slate-700">Analyze many companies at once (Task 2: rank 10-20 real companies)</summary>
        <textarea className="border border-line rounded p-2 w-full mt-2 h-32 bg-white" placeholder="One website per line" value={batch} onChange={e => setBatch(e.target.value)} aria-label="Websites, one per line" />
        <div className="flex gap-2 mt-2"><Btn onClick={() => setBatch(SAMPLE.join("\n"))}>Fill suggested list</Btn><Btn primary disabled={running || !batch.trim()} onClick={runBatch}>{running ? "Running…" : "Analyze all"}</Btn></div>
        <p className="text-slate-500 mt-1">Each site takes roughly 10-60 seconds. Suggested list = real Bengaluru-linked B2B companies; check they suit your story.</p>
        <ul className="mt-2 space-y-1">{log.map((l, i) => <li key={i}>{l.state === "ok" ? "Done" : l.state === "failed" ? "Failed" : "Working"}: {l.u} {l.text && <span className="text-slate-500">({l.text})</span>}</li>)}</ul></details>
      <input className="border border-line rounded px-3 py-2 w-full mt-6 bg-white" placeholder="Search by name or industry" value={q} onChange={e => setQ(e.target.value)} aria-label="Search companies" />
      <Err msg={s.error} />
      <table className="w-full mt-3 text-sm bg-white border border-line"><thead className="text-left bg-slate-50"><tr><th className="p-2">Company</th><th>Industry</th><th>Location</th><th>Confidence</th><th className="text-right pr-3">Score</th></tr></thead>
        <tbody>{s.data?.map(c => <tr key={c.id} className="border-t border-line hover:bg-slate-50 cursor-pointer" onClick={() => open(c.id)}>
          <td className="p-2 font-medium">{c.name} {c.is_demo && <Demo />}</td><td>{c.industry}</td><td>{c.location}</td><td><Conf v={c.confidence} /></td><td className="text-right pr-3 tabular-nums font-semibold">{c.opportunity_score ?? "n/a"}</td></tr>)}</tbody></table>
      {s.data?.length === 0 && <p className="mt-4 text-slate-600">No companies match. Analyze a website above or load demo data from the Today page.</p>}
    </div>
  );
}

/* ---------- TRIGGERS ---------- */
function Triggers({ open }) {
  const [noise, setNoise] = useState(false);
  const [s] = useLoad(() => api("/api/triggers"));
  const rows = (s.data || []).filter(t => noise || !t.is_noise);
  return (
    <div><div className="flex justify-between items-end mb-4"><h1 className="text-3xl font-bold">Triggers</h1>
      <label className="text-sm flex gap-2"><input type="checkbox" checked={noise} onChange={e => setNoise(e.target.checked)} /> Show noise</label></div><Err msg={s.error} />
      <ul className="divide-y divide-line border-y border-line bg-white">{rows.map(t => <li key={t.id} className={`p-3 text-sm ${t.is_noise ? "opacity-60" : ""}`}>
        <button className="font-semibold hover:underline" onClick={() => open(t.company_id)}>{t.company}</button> <span className="text-xs text-slate-500">{t.detected_at.slice(0, 10)}</span> <b className="ml-2">{t.is_noise ? "NOISE" : t.importance.toUpperCase()}</b>
        <p>{t.description}</p>{!t.is_noise && <p className="text-slate-600">{t.recommended_action}</p>}</li>)}</ul></div>
  );
}

/* ---------- SHELL ---------- */
export default function App() {
  const [page, setPage] = useState("today"); const [sel, setSel] = useState(null); const [draft, setDraft] = useState(false);
  const open = (id, d = false) => { setSel(id); setDraft(d); setPage("company"); };
  const nav = [["today", "Today"], ["companies", "Companies"], ["triggers", "Triggers"]];
  return (
    <div>
      <header className="bg-ink text-white"><div className="max-w-5xl mx-auto px-4 py-3 flex items-center gap-6 flex-wrap">
        <b className="text-lg">Company Action Intelligence</b>
        <nav className="flex gap-4">{nav.map(([k, l]) => <button key={k} onClick={() => setPage(k)} className={`py-1 border-b-2 ${page === k ? "border-white" : "border-transparent text-slate-300 hover:text-white"}`}>{l}</button>)}</nav></div></header>
      <main className="max-w-5xl mx-auto px-4 py-8">
        {page === "today" && <Today open={open} />}
        {page === "companies" && <Companies open={open} />}
        {page === "triggers" && <Triggers open={open} />}
        {page === "company" && <Company id={sel} draft={draft} back={() => setPage("today")} />}
      </main>
    </div>
  );
}
