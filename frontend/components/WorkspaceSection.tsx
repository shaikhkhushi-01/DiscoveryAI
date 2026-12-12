"use client";

import { FormEvent, useEffect, useState } from "react";

type SectionKey = "research-gaps" | "knowledge-graph" | "trends" | "hypotheses" | "experiments";
type Config = { title: string; eyebrow: string; description: string; endpoint: string; method?: "GET" | "POST"; protected?: boolean; actionLabel?: string; placeholder?: string; bodyKey?: string };

const configs: Record<SectionKey, Config> = {
  "research-gaps": {
    title: "Research Gaps", eyebrow: "EVIDENCE-BASED OPPORTUNITIES",
    description: "Candidate research gaps detected from the indexed literature. Review source evidence before treating a candidate as a validated gap.",
    endpoint: "/api/v1/public/gaps?limit=50",
  },
  "knowledge-graph": {
    title: "Knowledge Graph", eyebrow: "CONNECTED SCIENTIFIC KNOWLEDGE",
    description: "Explore the nodes and relationships stored in the DiscoveryAI knowledge graph.",
    endpoint: "/api/v1/knowledge-graph/overview", protected: true,
  },
  trends: {
    title: "Trends", eyebrow: "RESEARCH LANDSCAPE",
    description: "Topic and publication trend signals calculated from the available research corpus.",
    endpoint: "/api/v1/public/trends?limit=50",
  },
  hypotheses: {
    title: "Hypotheses", eyebrow: "RESEARCH HYPOTHESIS GENERATION",
    description: "Generate candidate hypotheses from a research question using the indexed corpus. Treat outputs as proposals that require expert review.",
    endpoint: "/api/v1/intelligence/hypotheses", method: "POST", protected: true,
    actionLabel: "Generate hypotheses", placeholder: "e.g. How can retrieval evaluation improve evidence grounding in scientific RAG systems?", bodyKey: "question",
  },
  experiments: {
    title: "Experiments", eyebrow: "DISCOVERY WORKFLOW",
    description: "Run the available discovery workflow to turn a research question into structured next-step suggestions. This version does not yet save or execute laboratory/computational experiments.",
    endpoint: "/api/v1/agents/discover", method: "POST", protected: true,
    actionLabel: "Run discovery workflow", placeholder: "Describe the research question or candidate gap you want to investigate…", bodyKey: "question",
  },
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://discoveryai-6dmk.onrender.com";

export default function WorkspaceSection({ section }: { section: SectionKey }) {
  const config = configs[section];
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [question, setQuestion] = useState("");
  const [data, setData] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [authRequired, setAuthRequired] = useState(false);
  const [serviceState, setServiceState] = useState<"connecting" | "ready" | "error">("connecting");
  const [reviewBusy, setReviewBusy] = useState(false);

  useEffect(() => {
    const saved = window.sessionStorage.getItem("discoveryai_access_token") || "";
    setToken(saved);
  }, []);

  async function request(url: string, options: RequestInit = {}) {
    const response = await fetch(API_BASE + url, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: "Bearer " + token } : {}),
        ...(options.headers || {}),
      },
      cache: "no-store",
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail || payload);
      throw new Error(detail || "Request failed (" + response.status + ").");
    }
    return payload;
  }

  async function load() {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await request(config.endpoint);
      setData(result);
      setServiceState("ready");
    } catch (e) {
      setServiceState("error");
      setError(e instanceof Error ? e.message : "Could not load this section.");
    } finally { setBusy(false); }
  }

  useEffect(() => {
    if (!config.protected || token) void load();
    // Reload when the user signs in; config is stable for the selected section.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, section]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(API_BASE + "/api/v1/auth/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Sign-in failed. Check your credentials.");
      window.sessionStorage.setItem("discoveryai_access_token", payload.access_token);
      setToken(payload.access_token); setPassword(""); setNotice("Signed in successfully.");
    } catch (e) { setError(e instanceof Error ? e.message : "Sign-in failed."); }
    finally { setBusy(false); }
  }

  async function register(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(API_BASE + "/api/v1/auth/register", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim().toLowerCase(), password, full_name: fullName.trim() || null }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        if (response.status === 409) throw new Error("This email is already registered in the current database. Switch to Sign in.");
        throw new Error(payload.detail || "Account creation failed.");
      }
      setPassword(""); setAuthMode("login"); setNotice("Account created. Sign in to continue.");
    } catch (e) { setError(e instanceof Error ? e.message : "Account creation failed."); }
    finally { setBusy(false); }
  }

  async function runAction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (question.trim().length < 5) { setError("Please enter a research question with at least 5 characters."); return; }
    setBusy(true); setError(""); setNotice(""); setData(null);
    try {
      const result = await request(config.endpoint, {
        method: config.method || "POST",
        body: JSON.stringify({ [config.bodyKey || "question"]: question.trim() }),
      });
      setData(result); setNotice("Request completed. Review the output and verify its evidence before relying on it.");
    } catch (e) { setError(e instanceof Error ? e.message : "The request failed."); }
    finally { setBusy(false); }
  }

  const needsAction = config.method === "POST";

  async function runGapReview(candidate: any, mode: "critic" | "report") {
    if (!token) {
      setAuthRequired(true);
      setError("Sign in to run the evidence review and generate a research opportunity report.");
      return;
    }
    const title = String(candidate.title || candidate.topic || candidate.name || "Research opportunity");
    const description = String(candidate.description || candidate.rationale || candidate.summary || "");
    setReviewBusy(true); setError(""); setNotice(""); setData(null);
    try {
      const result = await request("/api/v1/gaps/" + mode, {
        method: "POST",
        body: JSON.stringify({ title, description, limit: 8 }),
      });
      setData(result);
      setNotice(mode === "critic"
        ? "Evidence review completed. Read the verdict, rationale and source excerpts before drawing conclusions."
        : "Opportunity report generated. Proposed directions and experiments are not experimental findings.");
    } catch (e) {
      setServiceState("error");
      setError(e instanceof Error ? e.message : "Evidence review could not be completed.");
    } finally { setReviewBusy(false); }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="/"><span className="brand-mark">D</span><div><strong>DiscoveryAI</strong><small>Scientific Intelligence</small></div></a>
        <nav>
          <a className="nav-item" href="/">Overview</a>
          <a className={section === "research-gaps" ? "nav-item active" : "nav-item"} href="/research-gaps">Research Gaps</a>
          <a className={section === "knowledge-graph" ? "nav-item active" : "nav-item"} href="/knowledge-graph">Knowledge Graph</a>
          <a className="nav-item" href="/papers">Papers</a>
          <a className={section === "trends" ? "nav-item active" : "nav-item"} href="/trends">Trends</a>
          <a className={section === "hypotheses" ? "nav-item active" : "nav-item"} href="/hypotheses">Hypotheses</a>
          <a className={section === "experiments" ? "nav-item active" : "nav-item"} href="/experiments">Experiments</a>
        </nav>
        <div className="sidebar-bottom"><div className="status"><span className="live-dot" /> Connected workspace</div><div className="version">DiscoveryAI · Research tools</div></div>
      </aside>
      <section className="workspace">
        <header className="topbar"><div><p className="eyebrow">SCIENTIFIC DISCOVERY WORKSPACE</p><h1>{config.title}</h1></div><div className="top-actions"><span className="demo-pill">{error || serviceState === "error" ? "NEEDS ATTENTION" : config.protected && !token ? "SIGN IN REQUIRED" : serviceState === "ready" ? "LIVE DATA" : "CONNECTING"}</span><a className="icon-btn" href="/">⌂</a></div></header>
        <div className="content">
          <section className="panel">
            <span className="label">{config.eyebrow}</span>
            <h2 style={{ font: "600 25px 'Space Grotesk'", margin: "8px 0" }}>{config.title}</h2>
            <p style={{ color: "#8490a2", fontSize: 12, lineHeight: 1.7, maxWidth: 850 }}>{config.description}</p>
            {(config.protected || authRequired) && !token ? (
              <form onSubmit={authMode === "login" ? signIn : register} style={{ display: "grid", gap: 12, maxWidth: 430, marginTop: 22 }}>
                <div className="notice"><span>i</span><div><strong>{authMode === "login" ? "Sign in required" : "Create a researcher account"}</strong><br />{authMode === "login" ? "Use an account in the current database. Older Neon accounts were not automatically migrated." : "Create an account in the current DiscoveryAI database to use protected research tools."}</div></div>
                {authMode === "register" && <label style={labelStyle}>Full name (optional)<input type="text" maxLength={150} autoComplete="name" value={fullName} onChange={e=>setFullName(e.target.value)} style={inputStyle}/></label>}
                <label style={labelStyle}>Email<input type="email" required autoComplete="username" value={email} onChange={e=>setEmail(e.target.value)} style={inputStyle}/></label>
                <label style={labelStyle}>Password<input type="password" required minLength={8} maxLength={128} autoComplete={authMode === "login" ? "current-password" : "new-password"} value={password} onChange={e=>setPassword(e.target.value)} style={inputStyle}/>{authMode === "register" && <small className="muted">At least 8 characters.</small>}</label>
                <button className="primary" disabled={busy}>{busy ? (authMode === "login" ? "Signing in…" : "Creating account…") : (authMode === "login" ? "Sign in" : "Create account")}</button>
                <button type="button" className="text-btn" style={{justifySelf:"start"}} onClick={()=>{setAuthMode(authMode === "login" ? "register" : "login");setError("");setNotice("");}}>{authMode === "login" ? "New here? Create account" : "Already registered? Sign in"}</button>
              </form>
            ) : needsAction ? (
              <form onSubmit={runAction} style={{ display: "grid", gap: 12, maxWidth: 800, marginTop: 22 }}>
                <label style={labelStyle}>Research question<textarea required minLength={5} value={question} onChange={e=>setQuestion(e.target.value)} placeholder={config.placeholder} rows={4} style={{...inputStyle, resize:"vertical"}}/></label>
                <div><button className="primary" disabled={busy}>{busy ? "Working…" : config.actionLabel}</button></div>
              </form>
            ) : (
              <div style={{ display:"flex", gap:10, alignItems:"center", marginTop:18 }}>
                <button className="primary" onClick={load} disabled={busy}>{busy ? "Loading…" : "Refresh data"}</button>
                <span className="muted">Live API response · no illustrative sample records</span>
              </div>
            )}
            {error && <div role="alert" style={{ marginTop:16, color:"#ff9d9d", fontSize:12 }}>{error}</div>}
            {notice && <div role="status" className="notice" style={{ marginTop:16 }}>{notice}</div>}
          </section>
          {data !== null && <section className="panel" style={{ marginTop:16 }}>
            <div className="panel-head"><div><span className="label">LIVE RESPONSE</span><h3>{needsAction ? "Generated output" : "Retrieved records"}</h3></div><span className="muted">{Array.isArray(data) ? data.length + " items" : "API result"}</span></div>
            <ResultView value={data} onGapAction={section === "research-gaps" ? runGapReview : undefined} busy={reviewBusy}/>
          </section>}
        </div>
      </section>
    </main>
  );
}

function ResultView({ value, onGapAction, busy = false }: { value: any; onGapAction?: (candidate: any, mode: "critic" | "report") => void; busy?: boolean }) {
  if (Array.isArray(value)) {
    if (!value.length) return <div className="result-empty"><strong>No records in this view</strong><span>The connected corpus has not returned matching records yet.</span></div>;
    return <div className="result-list">{value.map((item, index) => {
      if (!item || typeof item !== "object") return <div className="result-row" key={index}>{String(item)}</div>;
      const title = item.title || item.topic || item.name || item.label || item.statement || item.hypothesis || "Research record";
      const summary = item.rationale || item.description || item.summary || item.synthesis || item.executive_summary || "";
      const evidence = item.evidence || item.sources || item.evidence_ids || [];
      const status = item.status || item.verdict || item.evidence_status || item.confidence;
      return <article className="result-card" key={item.id ?? item.paper_id ?? index}>
        <div className="result-card-head"><div><span className="result-index">RECORD {String(index + 1).padStart(2, "0")}</span><h4>{String(title)}</h4></div>{status && <span className="result-status">{String(status).replace(/_/g, " ")}</span>}</div>
        {summary && <p className="result-summary">{String(summary)}</p>}
        <div className="result-meta">
          {item.gap_type && <span>{String(item.gap_type).replace(/_/g, " ")}</span>}
          {item.evidence_count !== undefined && <span>{item.evidence_count} evidence links</span>}
          {item.distinct_paper_count !== undefined && <span>{item.distinct_paper_count} distinct papers</span>}
          {item.year && <span>{item.year}</span>}
        </div>
        {Array.isArray(evidence) && evidence.length > 0 && <details className="result-evidence"><summary>Inspect supporting evidence ({evidence.length})</summary><div>{evidence.map((entry: any, i: number) => <p key={i}>{typeof entry === "string" ? entry : entry.excerpt || entry.text || entry.title || JSON.stringify(entry)}</p>)}</div></details>}
        {onGapAction && <div className="result-actions"><button type="button" className="secondary-action" disabled={busy} onClick={() => onGapAction(item, "critic")}>Review evidence</button><button type="button" className="primary-action" disabled={busy} onClick={() => onGapAction(item, "report")}>Build opportunity report</button></div>}
        <details className="result-technical"><summary>Technical record</summary><pre>{JSON.stringify(item, null, 2)}</pre></details>
      </article>;
    })}</div>;
  }
  if (value && typeof value === "object") {
    const entries = Object.entries(value).filter(([key]) => !["items", "sources", "plans", "themes", "research_gaps", "hypotheses", "disagreements", "evidence_synthesis", "research_directions", "proposed_experiments"].includes(key));
    const collections = ["items", "sources", "plans", "themes", "research_gaps", "hypotheses", "disagreements", "evidence_synthesis", "research_directions", "proposed_experiments"].filter(key => Array.isArray(value[key]) && value[key].length);
    return <div className="structured-result">
      {value.executive_summary && <p className="result-lead">{String(value.executive_summary)}</p>}
      {value.answer && <p className="result-lead">{String(value.answer)}</p>}
      {value.rationale && <p className="result-lead">{String(value.rationale)}</p>}
      {entries.map(([key, item]) => <div className="result-field" key={key}><span>{key.replace(/_/g, " ")}</span>{item && typeof item === "object" ? <pre>{JSON.stringify(item, null, 2)}</pre> : <p>{String(item ?? "—")}</p>}</div>)}
      {collections.map(key => <section className="result-collection" key={key}><div className="result-collection-head"><h4>{key.replace(/_/g, " ")}</h4><span>{value[key].length} records</span></div><ResultView value={value[key]} onGapAction={onGapAction} busy={busy}/></section>)}
      {value.limitations && Array.isArray(value.limitations) && <div className="result-caveat"><strong>Limitations</strong><ul>{value.limitations.map((item: any, i: number) => <li key={i}>{String(item)}</li>)}</ul></div>}
      {value.warning && <p className="result-caveat">{String(value.warning)}</p>}
      {value.proposal_disclaimer && <p className="result-caveat">{String(value.proposal_disclaimer)}</p>}
      <details className="result-technical"><summary>Full API response</summary><pre>{JSON.stringify(value, null, 2)}</pre></details>
    </div>;
  }
  return <pre className="result-raw">{String(value ?? "No data returned.")}</pre>;
}

const labelStyle: React.CSSProperties = { color:"#aeb9c8", fontSize:12, display:"grid", gap:6 };
const inputStyle: React.CSSProperties = { width:"100%", padding:"11px 12px", border:"1px solid #293747", borderRadius:8, background:"#070c13", color:"#e9edf5", outline:"none", font:"12px 'DM Sans'" };
const preStyle: React.CSSProperties = { whiteSpace:"pre-wrap", overflowX:"auto", color:"#9eacbd", background:"#070c13", border:"1px solid #1a2634", borderRadius:8, padding:12, fontSize:10, lineHeight:1.6, marginTop:8 };
