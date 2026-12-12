"use client";

import { useEffect, useState, type ReactNode } from "react";
import { Cloud, LayoutDashboard, FolderOpen, UploadCloud, Activity, Settings, LogOut, Sun, Moon, ShieldCheck } from "lucide-react";
import "./cloudvault.css";

export const API_URL = "http://localhost:8000";
export type User = { id: string; username: string; created_at?: string };
export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); this.name = "ApiError"; }
}
export async function api(path: string, init: RequestInit = {}, redirectOn401 = true) {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, credentials: "include", cache: "no-store" });
  } catch {
    throw new ApiError(0, "Cannot reach CloudVault API. Check that FastAPI is running on port 8000 and use localhost for both apps.");
  }
  if (!response.ok) {
    if (response.status === 401 && redirectOn401) {
      window.location.replace("/login");
    }
    const data = await response.json().catch(() => null);
    throw new ApiError(response.status, typeof data?.detail === "string" ? data.detail : `Request failed (${response.status}).`);
  }
  return response;
}
export function errorMessage(error: unknown) { return error instanceof Error ? error.message : "Something went wrong."; }
export function isUnauthorized(error: unknown) { return error instanceof ApiError && error.status === 401; }
export function useTheme() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  useEffect(() => { try { if (localStorage.getItem("cv-theme") === "dark") setTheme("dark"); } catch {} }, []);
  function toggle() {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    try { localStorage.setItem("cv-theme", next); } catch {}
  }
  return { theme, toggle };
}
export function Brand() { return <div className="cv-brand"><span className="cv-brand-icon"><Cloud size={26}/></span><div><strong>CloudVault</strong><small>DOCUMENT WORKSPACE</small></div></div>; }
export function Notice({ children, error = false }: { children: ReactNode; error?: boolean }) { return <div className={`cv-notice ${error ? "cv-error" : ""}`} role={error ? "alert" : "status"}>{children}</div>; }
export function AuthGate({ children }: { children: (user: User) => ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api("/api/auth/me", {}, false).then(r => r.json()).then((data: User) => { if (active) setUser(data); }).catch(e => {
      if (!active) return;
      if (isUnauthorized(e)) window.location.replace("/login");
      else setError(errorMessage(e));
    });
    return () => { active = false; };
  }, [attempt]);
  if (user) return <>{children(user)}</>;
  return <div className="cv cv-center"><div className="cv-card cv-gate"><Brand/>{error ? <><Notice error>{error}</Notice><button className="cv-primary" onClick={() => { setError(""); setAttempt(x => x + 1); }}>Retry connection</button><a href="/login">Go to sign in</a></> : <p role="status" className="cv-muted">Checking your session…</p>}</div></div>;
}
export function Shell({ user, active, children, onUpload }: { user: User; active: string; children: ReactNode; onUpload?: () => void }) {
  const { theme, toggle } = useTheme();
  const [logoutError, setLogoutError] = useState("");
  const [busy, setBusy] = useState(false);
  async function logout() {
    setBusy(true); setLogoutError("");
    try { await api("/api/auth/logout", { method: "POST" }); window.location.replace("/login"); }
    catch (e) { if (!isUnauthorized(e)) setLogoutError(errorMessage(e)); setBusy(false); }
  }
  const nav = [{ label: "Overview", href: "/", icon: LayoutDashboard }, { label: "Documents", href: "/#documents", icon: FolderOpen }, { label: "Activity logs", href: "/activity", icon: Activity }, { label: "Settings", href: "/settings", icon: Settings }];
  return <div className={`cv cv-shell ${theme === "dark" ? "cv-dark" : ""}`}>
    <aside className="cv-sidebar"><Brand/><div className="cv-nav-label">WORKSPACE</div><nav className="cv-nav">{nav.map(n => <a key={n.label} href={n.href} className={active === n.label ? "cv-active" : ""} aria-current={active === n.label ? "page" : undefined}><n.icon size={19}/>{n.label}</a>)}{onUpload ? <button onClick={onUpload}><UploadCloud size={19}/>Upload document</button> : <a href="/#upload"><UploadCloud size={19}/>Upload document</a>}</nav><div className="cv-sidebar-bottom"><div className="cv-local"><ShieldCheck size={19}/><div><strong>Local simulation</strong><small>No AWS billing · ₹0 cloud cost</small></div></div><div className="cv-account"><span className="cv-avatar">{user.username.slice(0, 2).toUpperCase()}</span><div><strong>{user.username}</strong><small>Signed in</small></div></div><button className="cv-logout" disabled={busy} onClick={logout}><LogOut size={18}/>{busy ? "Signing out…" : "Sign out"}</button>{logoutError && <p role="alert">{logoutError}</p>}</div></aside>
    <main className="cv-main"><div className="cv-top"><span>Workspace / <strong>{active}</strong></span><button className="cv-theme cv-secondary" onClick={toggle} title="Switch color theme">{theme === "light" ? <Moon size={17}/> : <Sun size={17}/>} {theme === "light" ? "Dark" : "Light"} mode</button></div>{children}<footer className="cv-footer">CloudVault · Local serverless architecture simulation</footer></main>
  </div>;
}
