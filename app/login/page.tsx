"use client";
import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, ShieldCheck, FileText, Cloud, Eye, EyeOff, Sun, Moon } from "lucide-react";
import { api, Brand, Notice, errorMessage, isUnauthorized, useTheme } from "../cloudvault";
export default function Login() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const { theme, toggle } = useTheme();
  useEffect(() => { let active = true; api("/api/auth/me", {}, false).then(() => { if (active) window.location.replace("/"); }).catch(e => { if (active && !isUnauthorized(e)) setError(errorMessage(e)); }).finally(() => { if (active) setChecking(false); }); return () => { active = false; }; }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setError(""); setMessage("");
    const body = JSON.stringify({ username: username.trim(), password });
    const request = { method: "POST", headers: { "Content-Type": "application/json" }, body };
    try {
      if (mode === "register") { await api("/api/auth/register", request, false); setMode("login"); setPassword(""); setMessage("Account created. Sign in with your new password."); }
      else { await api("/api/auth/login", request, false); await api("/api/auth/me", {}, false); window.location.replace("/"); }
    } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }
  return <div className={`cv cv-login ${theme === "dark" ? "cv-dark" : ""}`}><div className="cv-login-story"><Brand/><div className="cv-story-content"><div className="cv-kicker">LOCAL SERVERLESS WORKSPACE</div><h1>Make every<br/>document count.</h1><p>A private space to upload, extract, classify and manage your documents.</p><div className="cv-story-feature"><ShieldCheck size={23}/> Account-based access</div><div className="cv-story-feature"><FileText size={23}/> Document extraction and OCR</div><div className="cv-story-feature"><Cloud size={23}/> AWS services simulated locally</div></div><small>CloudVault · No AWS account or cloud charges</small></div><div className="cv-login-side"><button className="cv-secondary cv-login-theme" onClick={toggle}>{theme === "light" ? <Moon size={17}/> : <Sun size={17}/>} {theme === "light" ? "Dark" : "Light"} mode</button><div className="cv-login-form"><span className="cv-stat-icon cv-tone-wine"><ShieldCheck size={25}/></span><h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2><p className="cv-muted">{mode === "login" ? "Sign in to your CloudVault workspace." : "Choose a username and a unique password."}</p><div className="cv-tabs"><button className={mode === "login" ? "cv-tab-active" : ""} disabled={busy} onClick={() => { setMode("login");setError("");setMessage(""); }}>Sign in</button><button className={mode === "register" ? "cv-tab-active" : ""} disabled={busy} onClick={() => { setMode("register");setError("");setMessage(""); }}>Register</button></div>{error && <Notice error>{error}</Notice>}{message && <Notice>{message}</Notice>}<form onSubmit={submit}><label htmlFor="username">Username</label><input id="username" value={username} onChange={e => setUsername(e.target.value)} autoComplete="username" required minLength={3} maxLength={50} placeholder="Enter your username"/><label htmlFor="password">Password</label><div className="cv-password"><input id="password" type={show ? "text" : "password"} value={password} onChange={e => setPassword(e.target.value)} autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={8} maxLength={128} required placeholder="At least 8 characters"/><button type="button" aria-label={show ? "Hide password" : "Show password"} onClick={() => setShow(!show)}>{show ? <EyeOff size={18}/> : <Eye size={18}/>}</button></div><button className="cv-primary cv-submit" type="submit" disabled={busy || checking}>{checking ? "Checking session…" : busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}<ArrowRight size={18}/></button></form><p className="cv-footnote cv-muted">Local development only. Use a unique test password.</p></div></div></div>;
}
