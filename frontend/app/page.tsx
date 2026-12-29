"use client";

import { useEffect, useRef, useState } from "react";
import { apiGet, apiPost } from "../lib/api";

export default function Home() {
  const [active, setActive] = useState("Overview");
  const [live, setLive] = useState(false);
  const [overviewLoaded, setOverviewLoaded] = useState(false);
  const [gapsLoaded, setGapsLoaded] = useState(false);
  const [summary, setSummary] = useState({ papers: 0, concepts: 0, gaps: 0, evidence: 0 });
  const [liveGaps, setLiveGaps] = useState<any[]>([]);
  const [graphData, setGraphData] = useState<any>(null);
  const [recentPapers, setRecentPapers] = useState<any[]>([]);
  const [trendItems, setTrendItems] = useState<any[]>([]);
  const [query, setQuery] = useState("");
  const searchInputRef = useRef<HTMLInputElement>(null);
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [searchStatus, setSearchStatus] = useState("");
  const [searchAnswer, setSearchAnswer] = useState("");
  const [searching, setSearching] = useState(false);
  const [apiError, setApiError] = useState("");
  const [apiState, setApiState] = useState<"connecting" | "connected" | "partial" | "offline">("connecting");
  // Override with NEXT_PUBLIC_API_URL to point at the deployed backend.
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "https://discoveryai-6dmk.onrender.com";

  useEffect(() => {
    let cancelled = false;

    // Load each endpoint independently: a trends failure must not hide working
    // overview/gap data and leave every dashboard metric at zero.
    apiGet("/api/v1/public/overview")
      .then((overview) => {
        if (cancelled) return;
        setSummary((current) => ({
          ...current,
          papers: overview.papers_indexed ?? 0,
          concepts: overview.concepts ?? 0,
          evidence: overview.evidence_links ?? 0,
        }));
        setOverviewLoaded(true);
        setLive(true);
        setApiState((current) => current === "offline" ? "partial" : "connected");
      })
      .catch(() => {
        if (!cancelled) { setApiError("Could not load overview metrics from the live API."); setApiState("offline"); }
      });

    apiGet("/api/v1/public/gaps?limit=10")
      .then((g) => {
        if (cancelled) return;
        setLiveGaps((g.items || []).map((x: any) => ({
          title: x.title || x.topic || "Untitled research gap",
          type: x.gap_type || x.type || "Research gap",
          score: x.discovery_score ?? x.score ?? x.confidence ?? "—",
          evidence: x.retrieval_evidence_count ?? x.evidence_count ?? 0,
        })));
        setSummary((current) => ({ ...current, gaps: g.count ?? (g.items || []).length }));
        setGapsLoaded(true);
        setLive(true);
        setApiState((current) => current === "offline" ? "partial" : "connected");
      })
      .catch(() => {
        if (!cancelled) { setApiError("Research-gap data could not be loaded from the live API."); setApiState((current) => current === "connected" ? "partial" : "offline"); }
      });

    apiGet("/api/v1/public/graph?limit=100").then((data) => { if (!cancelled) setGraphData(data); }).catch(() => undefined);
    apiGet("/api/v1/public/papers?limit=8").then((data) => { if (!cancelled) setRecentPapers(Array.isArray(data.items) ? data.items : []); }).catch(() => undefined);
    apiGet("/api/v1/public/trends?limit=20").then((data) => { if (!cancelled) setTrendItems(Array.isArray(data.items) ? data.items : []); }).catch(() => undefined);

    return () => { cancelled = true; };
  }, []);

  const groupedSearchResults = (() => {
    type EvidenceGroup = { title: string; year: string; items: { item: any; index: number }[] };
    const groups = new Map<string, EvidenceGroup>();
    searchResults.forEach((item: any, index: number) => {
      const title = item.title || item.paper_title || item.node_name || "Evidence result";
      const key = String(item.paper_id ?? item.document_id ?? title);
      const group: EvidenceGroup = groups.get(key) ?? { title, year: item.year || "", items: [] };
      group.items.push({ item, index });
      groups.set(key, group);
    });
    return Array.from(groups.values());
  })();

  const runSearch = async () => {
    if (!query.trim() || searching) return;
    setSearching(true);
    setSearchStatus("");
    setSearchResults([]);
    setSearchAnswer("");
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45000);
    try {
      const response = await fetch(`${apiBase}/api/v1/public/graph-rag/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query.trim(), limit: 8 }),
        cache: "no-store",
        signal: controller.signal,
      });
      if (!response.ok) throw new Error(`API request failed (${response.status})`);
      const data = await response.json();
      const results = Array.isArray(data.sources) ? data.sources : [];
      setSearchResults(results);
      setSearchAnswer(typeof data.answer === "string" ? data.answer : "The API returned evidence but no answer text.");
      setSearchStatus(results.length ? `Answer generated from ${results.length} retrieved evidence item${results.length === 1 ? "" : "s"}.` : "No relevant evidence was identified within the indexed corpus and search scope.");
    } catch (error) {
      setSearchResults([]);
      setSearchStatus(error instanceof Error && error.name === "AbortError" ? "Search timed out after 45 seconds. The backend retrieval or database service may be unavailable." : error instanceof Error ? `Search failed: ${error.message}` : "Search failed: the API could not be reached.");
    } finally {
      window.clearTimeout(timeout);
      setSearching(false);
    }
  };

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">D</span><div><strong>DiscoveryAI</strong><small>Scientific Intelligence</small></div></div>
        <nav>
          {[
            ["Overview", "/"],
            ["Research Gaps", "/research-gaps"],
            ["Knowledge Graph", "/knowledge-graph"],
            ["Papers", "/papers"],
            ["Trends", "/trends"],
            ["Hypotheses", "/hypotheses"],
            ["Experiments", "/experiments"],
          ].map(([item, href]) => (
            <a key={item} href={href} className={item === "Overview" ? "nav-item active" : "nav-item"}>
              <span className="nav-dot" />{item}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="status"><span className="live-dot" /> Pipeline ready</div>
          <div className="version">DiscoveryAI v0.1 · Phase 4 foundation</div>
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">SCIENTIFIC DISCOVERY WORKSPACE</p>
            <h1>{active}</h1>
          </div>
          <div className="top-actions">
            <span className={apiState === "connected" ? "demo-pill live-pill" : "demo-pill"}>{apiState === "connected" ? "LIVE DATA" : apiState === "partial" ? "PARTIAL DATA" : apiState === "offline" ? "API OFFLINE" : "CONNECTING"}</span>
            <button className="icon-btn" type="button" aria-label="Focus research search" onClick={() => searchInputRef.current?.focus()}>⌕</button>
            <div className="avatar" aria-label="Research workspace">D</div>
          </div>
        </header>

        <div className="content">
          <section className="hero">
            <div>
              <span className="label">RESEARCH OPPORTUNITY ENGINE</span>
              <h2>Find what the literature<br /><em>has not answered yet.</em></h2>
              <p>Evidence-grounded analysis across papers, methods, datasets, experiments and research gaps.</p>
              <div className="search-box"><span aria-hidden="true">⌕</span><input ref={searchInputRef} value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === "Enter" && runSearch()} placeholder="Ask a question about the indexed literature…" /><button onClick={runSearch} disabled={searching || !query.trim()}>{searching ? "Searching…" : "Explore"}</button></div>{searchStatus && <p className="muted" role="status" aria-live="polite" style={{ marginTop: 10 }}>{searchStatus}</p>}{searchAnswer && <div className="panel" style={{ marginTop: 12 }}><span className="label">EVIDENCE-GROUNDED ANSWER</span><AnswerWithCitations answer={searchAnswer} /></div>}{searchResults.length > 0 && <div className="search-results">{groupedSearchResults.map((group, groupIndex) => <section key={`${group.title}-${groupIndex}`} style={{ border: "1px solid rgba(148,163,184,.2)", borderRadius: 12, padding: 16, marginTop: 12 }}><div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "baseline", flexWrap: "wrap" }}><strong>{group.title}</strong><span>{group.items.length} evidence passage{group.items.length === 1 ? "" : "s"}{group.year ? ` · ${group.year}` : ""}</span></div>{group.items.map(({ item, index }) => <div id={`evidence-${index + 1}`} key={item.id ?? `${item.paper_id ?? "result"}-${index}`} style={{ scrollMarginTop: 24, borderTop: "1px solid rgba(148,163,184,.14)", marginTop: 12, paddingTop: 12 }}><span style={{ fontSize: 12, opacity: .75 }}>Evidence {index + 1}{item.section ? ` · ${item.section}` : item.relationship ? ` · ${item.relationship}` : ""}</span>{item.text && <p style={{ marginTop: 6 }}>{item.text}</p>}</div>)}</section>)}</div>}
              <div className="prompt-suggestions" style={{ display: "flex", flexWrap: "wrap", gap: 7, marginTop: 12 }}>
                {["What evidence supports masked language modelling in BERT?", "Compare retrieval methods for scientific literature.", "Which limitations are reported across these papers?"].map((prompt) => <button type="button" className="prompt-chip" key={prompt} onClick={() => setQuery(prompt)}>{prompt}</button>)}
              </div>
            </div>
            <div className="hero-orbit"><div className="orbit-ring ring-1" /><div className="orbit-ring ring-2" /><div className="orbit-core">KG<br /><small>REASONING</small></div><span className="node n1">Papers</span><span className="node n2">Methods</span><span className="node n3">Gaps</span><span className="node n4">Evidence</span></div>
          </section>

          <div className="notice"><span>i</span><div><strong>{apiState === "connected" ? "Research services responding" : apiState === "partial" ? "Partial service availability" : apiState === "offline" ? "Live services unavailable" : "Connecting to research services"}</strong><br />{apiState === "connected" ? "Metrics are retrieved from the connected knowledge graph and research-gap service. Counts describe this indexed corpus only." : apiError || "Live records will appear when the API responds. No illustrative metrics are substituted."}</div></div>

          <section className="quick-start" aria-label="Research workflow">
            <a className="quick-card" href="/papers"><span>01 / BUILD CORPUS</span><strong>Curate scientific papers</strong><small>Upload PDFs and follow extraction and indexing status.</small></a>
            <a className="quick-card" href="/research-gaps"><span>02 / EXAMINE EVIDENCE</span><strong>Review research opportunities</strong><small>Inspect candidate gaps and challenge their supporting evidence.</small></a>
            <a className="quick-card" href="/hypotheses"><span>03 / FORM A TEST</span><strong>Develop a hypothesis</strong><small>Turn a supported direction into a falsifiable proposal.</small></a>
          </section>

          <section className="stats-grid">
            <Stat label="Papers indexed" value={summary.papers.toLocaleString()} delta={overviewLoaded ? "API result" : "not loaded"} />
            <Stat label="Knowledge graph concepts" value={summary.concepts.toLocaleString()} delta={overviewLoaded ? "API result" : "not loaded"} />
            <Stat label="Candidate research gaps" value={summary.gaps.toLocaleString()} delta={gapsLoaded ? "API result" : "not loaded"} />
            <Stat label="Knowledge graph relationships" value={summary.evidence.toLocaleString()} delta={overviewLoaded ? "API result" : "not loaded"} />
          </section>

          <section className="grid-2">
            <div className="panel">
              <div className="panel-head"><div><span className="label">OPPORTUNITIES</span><h3>Research gaps detected</h3></div><a className="text-btn" href="/research-gaps">View all →</a></div>
              <div className="gap-list">{liveGaps.length ? liveGaps.map((g) => <div className="gap-row" key={g.title}><div className="gap-icon">◈</div><div className="gap-main"><strong>{g.title}</strong><span>{g.type} · {g.evidence} evidence links</span></div><div className="score"><b>{g.score}</b><small>DS</small></div></div>) : <p className="muted">{live ? "No research gaps were returned by the API." : "Research gaps will appear when the live API is available."}</p>}</div>
            </div>

            <div className="panel">
              <div className="panel-head"><div><span className="label">RESEARCH LANDSCAPE</span><h3>Topic activity</h3></div><span className="muted">2019 — 2025</span></div>
              <div className="chart" style={{ minHeight: 180, display: "block", overflowY: "auto" }}>{trendItems.length ? trendItems.slice(0,6).map((item:any)=><div key={item.topic} style={{display:"grid",gridTemplateColumns:"minmax(80px,1fr) 2fr auto",gap:8,alignItems:"center",padding:"8px 0",borderBottom:"1px solid #18212d"}}><span style={{fontSize:10,color:"#aeb9c8",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{item.topic}</span><span style={{height:6,background:"#182a32",borderRadius:8,overflow:"hidden"}}><i style={{display:"block",height:"100%",width:`${Math.max(3,Math.min(100,100*Number(item.total_papers||0)/Math.max(1,...trendItems.map((x:any)=>Number(x.total_papers||0)))))}%`,background:"#5ee7c4"}}/></span><small style={{fontSize:9,color:"#7d8ba0"}}>{item.total_papers} papers</small></div>):<p className="muted" style={{textAlign:"center",padding:30}}>No year-linked topic trend records are available in the indexed corpus.</p>}</div><div className="trend-note">Counts reflect indexed papers with publication-year metadata, not field-wide publication statistics.</div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-head"><div><span className="label">EVIDENCE EXPLORER</span><h3>Scientific knowledge landscape</h3></div><div className="legend"><span><i className="legend-dot paper" /> Papers</span><span><i className="legend-dot method" /> Methods</span><span><i className="legend-dot gap" /> Gaps</span></div></div>
            <DashboardGraph data={graphData} />
          </section>

          <section className="grid-2">
            <div className="panel">
              <div className="panel-head"><div><span className="label">PAPER INTELLIGENCE</span><h3>Recently analyzed</h3></div></div>
              <div className="paper-list">{recentPapers.length ? recentPapers.map((paper:any)=><div className="paper" key={paper.id}><div className="paper-file">PDF</div><div><strong>{paper.title || "Untitled indexed paper"}</strong><span>{paper.year || "Year not recorded"}{paper.doi ? ` · DOI: ${paper.doi}` : ""}</span></div></div>) : <p className="muted">No public paper metadata was returned. <a href="/papers">Open your document library →</a></p>}</div>
            </div>
            <div className="panel opportunity"><span className="label">NEXT DISCOVERY</span><h3>Turn a gap into a hypothesis.</h3><p>Validated gaps can flow into experiment planning, hypothesis generation and evidence-backed research reports.</p><a className="primary" href="/hypotheses">Open Discovery Flow →</a><div className="flow"><span>Gap</span><i>→</i><span>Hypothesis</span><i>→</i><span>Experiment</span></div></div>
          </section>
        </div>
      </section>
    </main>
  );
}

function DashboardGraph({ data }: { data: any }) {
  const nodes = Array.isArray(data?.nodes) ? data.nodes.slice(0, 36) : [];
  const ids = new Set(nodes.map((node: any) => String(node.id)));
  const edges = (Array.isArray(data?.edges) ? data.edges : []).filter((edge: any) => ids.has(String(edge.source)) && ids.has(String(edge.target)));
  const width=900,height=315;
  const points=new Map<string,{x:number;y:number}>();
  nodes.forEach((node:any,index:number)=>{const angle=2*Math.PI*index/Math.max(nodes.length,1)-Math.PI/2;const radius=105+(index%4)*22;points.set(String(node.id),{x:width/2+Math.cos(angle)*radius,y:height/2+Math.sin(angle)*radius*.8});});
  if(!nodes.length)return <div className="graph" style={{display:"grid",placeItems:"center"}}><p className="muted" style={{textAlign:"center",maxWidth:380}}>No connected graph records were returned. The graph endpoint may be reachable while the stored corpus has no relationships.</p></div>;
  return <div className="graph" style={{height:"auto",minHeight:315}}><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Knowledge graph of indexed papers and connected research entities" style={{display:"block",width:"100%",height:"auto",minHeight:260}}>
    {edges.map((edge:any,index:number)=>{const a=points.get(String(edge.source)),b=points.get(String(edge.target));return a&&b?<line key={index} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#40566a" strokeOpacity=".55" strokeWidth="1.2"><title>{edge.relationship}</title></line>:null;})}
    {nodes.map((node:any)=>{const p=points.get(String(node.id))!;const label=String(node.label||"Entity");const fill=label==="Paper"?"#5e8da0":label==="Method"?"#a28ad4":label==="ResearchGap"?"#5ee7c4":"#8297b4";return <g key={String(node.id)} transform={`translate(${p.x},${p.y})`}><circle r="5" fill={fill}/><text x="9" y="3" fill="#c4cedb" fontSize="10">{String(node.name||label).slice(0,24)}</text><title>{label}: {node.name}</title></g>;})}
  </svg><div style={{padding:"0 12px 10px",fontSize:9,color:"#718096"}}>{nodes.length} displayed nodes · {edges.length} relationships · bounded live sample{data?.truncated?" (more records available)":""}</div></div>;
}

function AnswerWithCitations({ answer }: { answer: string }) {
  let parsed: any = null;
  try {
    parsed = JSON.parse(answer);
  } catch {
    // Plain-text answers are supported too.
  }

  // Some providers wrap the structured response in an "answer" property.
  if (parsed && typeof parsed === "object" && typeof parsed.answer === "string") {
    try {
      parsed = JSON.parse(parsed.answer);
    } catch {
      return <CitationText text={parsed.answer} />;
    }
  }

  if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
    const entries = Object.entries(parsed).filter(([, value]) =>
      typeof value === "string" || (Array.isArray(value) && value.every((item) => typeof item === "string"))
    );
    if (entries.length > 0) {
      return (
        <div style={{ display: "grid", gap: 12, marginTop: 12 }}>
          {entries.map(([key, value]) => {
            const title = key.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
            const isRelated = /graph|related|entities/i.test(key);
            return (
              <section key={key} style={{ border: "1px solid rgba(148,163,184,.18)", borderRadius: 10, padding: 14, background: "rgba(15,23,42,.22)" }}>
                <h3 style={{ fontSize: 14, letterSpacing: ".04em", margin: "0 0 8px", color: "var(--foreground, #e5e7eb)" }}>{isRelated ? "Related graph entities" : title}</h3>
                {Array.isArray(value) ? (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 7 }}>
                    {value.map((item, index) => <span key={index} style={{ border: "1px solid rgba(148,163,184,.24)", borderRadius: 999, padding: "5px 9px", fontSize: 12 }}>{item}</span>)}
                  </div>
                ) : <CitationText text={String(value)} />}
              </section>
            );
          })}
        </div>
      );
    }
  }

  return <CitationText text={answer} />;
}

function CitationText({ text }: { text: string }) {
  const parts = text.split(/\[(VECTOR EVIDENCE\s+\d+(?:\s*,\s*VECTOR EVIDENCE\s+\d+)*)\]/g);
  return (
    <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.75, marginTop: 8 }}>
      {parts.map((part, index) => {
        if (index % 2 === 0) return <span key={index}>{part}</span>;
        return (
          <span key={index}>
            {part.split(/,\s*/).map((citation, citationIndex) => {
              const match = citation.match(/^VECTOR EVIDENCE\s+(\d+)$/);
              if (!match) return <span key={citationIndex}>{citation}</span>;
              const evidenceNumber = Number(match[1]);
              return (
                <a key={citationIndex} href={`#evidence-${evidenceNumber}`}
                  style={{ display: "inline-block", margin: "0 2px", color: "#5ee7c4", textDecoration: "underline", textUnderlineOffset: 3, fontWeight: 600 }}
                  title={`Jump to retrieved evidence ${evidenceNumber}`}>
                  [Evidence {evidenceNumber}]
                </a>
              );
            })}
          </span>
        );
      })}
    </p>
  );
}

function Stat({label,value,delta}:{label:string,value:string,delta:string}) {
  return <div className="stat"><span>{label}</span><strong>{value}</strong><small>{delta} <i>vs previous period</i></small></div>;
}
