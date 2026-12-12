"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { FileText, CheckCircle, Clock, Database, UploadCloud, FolderOpen, Download, Trash2, Search, ShieldCheck, RefreshCw, X } from "lucide-react";
import { api, AuthGate, Shell, Notice, errorMessage, isUnauthorized, type User } from "./cloudvault";

type Doc = { id: string; filename: string; size: number; status: string; uploaded_at: string; category?: string; word_count?: number; character_count?: number; extracted_text?: string };
type Stats = { total_documents: number; processed: number; pending: number; failed: number; storage_used: number };
const emptyStats: Stats = { total_documents: 0, processed: 0, pending: 0, failed: 0, storage_used: 0 };
const services = ["Amazon S3", "AWS Lambda", "DynamoDB", "API Gateway", "SQLite"];
const healthy = ["Connected", "Local Handler Ready", "Local API Active", "Healthy"];
function normalizeStats(data: Record<string, number>): Stats { return { total_documents: data.total_documents ?? 0, processed: data.processed_documents ?? data.processed ?? 0, pending: data.pending_documents ?? data.pending ?? 0, failed: data.failed_documents ?? data.failed ?? 0, storage_used: data.total_storage_mb ?? data.storage_used ?? 0 }; }
export default function Home() { return <AuthGate>{user => <Dashboard user={user}/>}</AuthGate>; }
function Dashboard({ user }: { user: User }) {
  const [stats, setStats] = useState(emptyStats);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [health, setHealth] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [healthError, setHealthError] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [category, setCategory] = useState("all");
  const [selected, setSelected] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [actionId, setActionId] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ text: string; error: boolean } | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const refreshBusy = useRef(false);
  const healthBusy = useRef(false);
  const refresh = useCallback(async () => {
    if (refreshBusy.current) return;
    refreshBusy.current = true;
    try {
      const [s, d] = await Promise.all([api("/api/stats"), api("/api/documents")]);
      const [nextStats, nextDocs] = await Promise.all([s.json(), d.json()]);
      setStats(normalizeStats(nextStats)); setDocs(nextDocs); setLoaded(true); setError("");
    } catch (e) { if (!isUnauthorized(e)) setError(errorMessage(e)); }
    finally { refreshBusy.current = false; }
  }, []);
  const refreshHealth = useCallback(async () => {
    if (healthBusy.current) return;
    healthBusy.current = true;
    try { const r = await api("/api/cloud-health"); const data = await r.json(); setHealth(data.services ?? {}); setHealthError(""); }
    catch (e) { if (!isUnauthorized(e)) setHealthError(errorMessage(e)); }
    finally { healthBusy.current = false; }
  }, []);
  useEffect(() => { void refresh(); void refreshHealth(); const a = setInterval(refresh, 5000); const b = setInterval(refreshHealth, 10000); return () => { clearInterval(a); clearInterval(b); }; }, [refresh, refreshHealth]);
  useEffect(() => { if (!selected) return; const close = (e: KeyboardEvent) => { if (e.key === "Escape") setSelected(null); }; window.addEventListener("keydown", close); return () => window.removeEventListener("keydown", close); }, [selected]);
  async function upload(file: File) {
    if (uploading) return;
    setUploading(true); setNotice(null);
    try {
      if (!/\.(pdf|docx|png|jpe?g)$/i.test(file.name)) throw new Error("Choose a PDF, DOCX, PNG or JPG file.");
      if (!file.size || file.size > 10 * 1024 * 1024) throw new Error("Files must be nonempty and at most 10 MB.");
      const body = new FormData(); body.append("file", file);
      const r = await api("/api/upload", { method: "POST", body }); const data = await r.json();
      setNotice({ text: `Uploaded ${data.filename}. Processing will update automatically.`, error: false }); void refresh();
    } catch (e) { if (!isUnauthorized(e)) setNotice({ text: errorMessage(e), error: true }); }
    finally { setUploading(false); if (input.current) input.current.value = ""; }
  }
  async function download(doc: Doc) {
    setActionId(doc.id); setNotice(null);
    try { const response = await api(`/api/documents/${encodeURIComponent(doc.id)}/download`); const url = URL.createObjectURL(await response.blob()); const a = document.createElement("a"); a.href = url; a.download = doc.filename; document.body.appendChild(a); a.click(); a.remove(); window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (e) { if (!isUnauthorized(e)) setNotice({ text: errorMessage(e), error: true }); }
    finally { setActionId(null); }
  }
  async function remove(doc: Doc) {
    if (!window.confirm(`Delete ${doc.filename}? This cannot be undone.`)) return;
    setActionId(doc.id); setNotice(null);
    try { await api(`/api/documents/${encodeURIComponent(doc.id)}`, { method: "DELETE" }); setDocs(old => old.filter(d => d.id !== doc.id)); setSelected(null); setNotice({ text: "Document deleted successfully.", error: false }); void refresh(); }
    catch (e) { if (!isUnauthorized(e)) setNotice({ text: errorMessage(e), error: true }); }
    finally { setActionId(null); }
  }
  const categories = [...new Set(docs.map(d => d.category || "Unknown"))].sort();
  const filtered = docs.filter(d => d.filename.toLowerCase().includes(query.trim().toLowerCase()) && (status === "all" || d.status === status) && (category === "all" || (d.category || "Unknown") === category));
  const detail = docs.find(d => d.id === selected);
  const cards = [{ label: "Total documents", value: stats.total_documents, icon: FileText, tone: "wine" }, { label: "Processed", value: stats.processed, icon: CheckCircle, tone: "green" }, { label: "Pending", value: stats.pending, icon: Clock, tone: "gold" }, { label: "Storage used", value: `${stats.storage_used} MB`, icon: Database, tone: "rose" }];
  return <Shell user={user} active="Overview" onUpload={() => { if (!uploading) input.current?.click(); }}>
    <section className="cv-hero" id="upload"><div><div className="cv-kicker">YOUR DOCUMENT WORKSPACE</div><h1>Welcome back, {user.username}.</h1><p>Upload, organize and process your documents in one secure local workspace.</p><div className="cv-hero-meta"><span className={`cv-dot ${error ? "cv-dot-bad" : loaded ? "cv-dot-good" : ""}`}/>{error ? "API connection issue" : loaded ? "Backend connected" : "Connecting to backend…"}</div></div><div className="cv-hero-action"><input ref={input} type="file" accept=".pdf,.docx,.png,.jpg,.jpeg" hidden disabled={uploading} onChange={e => { const file = e.target.files?.[0]; if (file) void upload(file); }}/><button className="cv-hero-btn" disabled={uploading} onClick={() => input.current?.click()}><UploadCloud size={21}/>{uploading ? "Uploading…" : "Upload document"}</button><small>PDF, DOCX, PNG, JPG · up to 10 MB</small></div></section>
    {error && <Notice error>{error} <button className="cv-link" onClick={refresh}>Retry</button></Notice>}{notice && <Notice error={notice.error}>{notice.text}</Notice>}
    <div className="cv-section-title"><h2>Overview</h2><button className="cv-secondary" onClick={() => { void refresh(); void refreshHealth(); }}><RefreshCw size={15}/>Refresh</button></div>
    <div className="cv-stats">{cards.map(c => <article key={c.label} className="cv-card cv-stat"><span className={`cv-stat-icon cv-tone-${c.tone}`}><c.icon size={23}/></span><p>{c.label}</p><strong>{loaded ? c.value : "—"}</strong></article>)}</div>
    <div className="cv-grid"><section className="cv-card cv-panel" id="documents"><div className="cv-section-title"><div><h2>Recent documents</h2><p className="cv-muted">Your private files · {docs.length} total</p></div><span className="cv-tag">{stats.failed} failed</span></div><div className="cv-filters"><label className="cv-search"><Search size={17}/><input aria-label="Search documents" placeholder="Search documents…" value={query} onChange={e => setQuery(e.target.value)}/></label><select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}><option value="all">All statuses</option><option value="processed">Processed</option><option value="pending">Pending</option><option value="failed">Failed</option></select><select aria-label="Category" value={category} onChange={e => setCategory(e.target.value)}><option value="all">All categories</option>{categories.map(c => <option key={c}>{c}</option>)}</select><button className="cv-secondary" onClick={() => {setQuery("");setStatus("all");setCategory("all");}}>Reset</button></div>
    {!loaded ? <div className="cv-empty"><FolderOpen size={34}/>{error ? "Unable to load documents." : "Loading your documents…"}</div> : !filtered.length ? <div className="cv-empty"><FolderOpen size={38}/><strong>{docs.length ? "No matching documents" : "No documents yet"}</strong><span>{docs.length ? "Try a different search or filter." : "Upload a document to get started."}</span></div> : <div className="cv-table-wrap"><table className="cv-table"><thead><tr><th>Document</th><th>Status</th><th>Category</th><th>Words</th><th>Uploaded (UTC)</th><th>Actions</th></tr></thead><tbody>{filtered.map(doc => <tr key={doc.id}><td><div className="cv-file"><FileText size={20}/><div><strong>{doc.filename}</strong><small>{(doc.size / 1024).toFixed(1)} KB</small></div></div></td><td><span className={`cv-pill cv-${doc.status === "processed" ? "processed" : doc.status === "failed" ? "failed" : "pending"}`}>{doc.status}</span></td><td>{doc.category || "Unknown"}</td><td>{doc.word_count ?? 0}</td><td>{doc.uploaded_at}</td><td><div className="cv-actions"><button className="cv-secondary" onClick={() => setSelected(doc.id)}>Details</button><button className="cv-icon-btn" aria-label={`Download ${doc.filename}`} title="Download" disabled={actionId !== null} onClick={() => void download(doc)}><Download size={17}/></button><button className="cv-icon-btn cv-delete" aria-label={`Delete ${doc.filename}`} title="Delete" disabled={doc.status === "pending" || actionId !== null} onClick={() => void remove(doc)}><Trash2 size={17}/></button></div></td></tr>)}</tbody></table></div>}<p className="cv-muted cv-footnote">Showing {filtered.length} of {docs.length} documents · refreshes every 5 seconds</p></section>
    <section className="cv-card cv-panel cv-infra"><div className="cv-section-title"><div><h2>Cloud infrastructure</h2><p className="cv-muted">Local service monitoring</p></div><ShieldCheck size={24}/></div>{healthError && <Notice error>{healthError}</Notice>}{services.map(service => { const state = healthError ? "Unavailable" : health[service] || "Checking…"; return <div className="cv-service" key={service}><div><strong>{service}</strong><small>{service === "SQLite" ? "Local metadata" : "Local simulation"}</small></div><span className={`cv-service-status ${healthy.includes(state) ? "cv-good" : state === "Checking…" ? "cv-muted" : "cv-bad"}`}><span className="cv-dot"/>{state}</span></div>; })}<div className="cv-cost"><span>Cloud billing</span><strong>₹0</strong><small>No real AWS services are deployed.</small></div></section></div>
    {detail && <div className="cv-overlay" onClick={() => setSelected(null)}><section className="cv-card cv-modal" role="dialog" aria-modal="true" aria-label="Document details" onClick={e => e.stopPropagation()}><div className="cv-section-title"><div><h2>{detail.filename}</h2><p className="cv-muted">Document processing results</p></div><button className="cv-icon-btn" autoFocus aria-label="Close details" onClick={() => setSelected(null)}><X size={22}/></button></div><div className="cv-details">{[["Category", detail.category || "Unknown"],["Words", detail.word_count ?? 0],["Characters", detail.character_count ?? 0],["Status", detail.status]].map(([label,value]) => <div key={label}><small>{label}</small><strong>{value}</strong></div>)}</div><h3>Extracted text</h3><pre className="cv-extracted">{detail.extracted_text?.trim() || "No extractable text available."}</pre></section></div>}
  </Shell>;
}
