"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";

export default function ResetPasswordPage() {
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [complete, setComplete] = useState(false);

  useEffect(() => {
    const resetToken = new URLSearchParams(window.location.search).get("token") || "";
    setToken(resetToken);
    if (resetToken) window.history.replaceState({}, document.title, "/reset-password");
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError("");
    if (!token) { setError("This reset link is missing its token. Request a new one."); return; }
    if (password !== confirm) { setError("The new password and confirmation do not match."); return; }
    if (password.length < 12) { setError("Use at least 12 characters."); return; }
    setBusy(true);
    try {
      const response = await fetch("/api/session/password/reset", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "This reset link is invalid or expired.");
      setComplete(true); setPassword(""); setConfirm(""); setToken("");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not reset password."); }
    finally { setBusy(false); }
  }

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="brand-mark">SI</div>
        <p className="eyebrow">SUPPORT INTELLIGENCE</p>
        <h1>Choose a new<br /><span>password.</span></h1>
        {complete ? (
          <div className="success-text"><strong>Password updated.</strong><p>All active sessions were revoked. If MFA is enabled, you will still need your authenticator when signing in.</p><Link href="/">Continue to sign in</Link></div>
        ) : (
          <form onSubmit={submit} className="login-form">
            <label>New password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
            <label>Confirm new password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} value={confirm} onChange={(event) => setConfirm(event.target.value)} required /></label>
            {error && <p className="error-text">{error}</p>}
            <button className="primary-button full-button" disabled={busy || !token}>{busy ? "Updating…" : "Reset password"}</button>
          </form>
        )}
        <p className="login-foot"><Link href="/forgot-password">Request another reset link</Link></p>
      </section>
      <aside className="login-aside"><div className="aside-content"><span className="aside-kicker">ACCOUNT RECOVERY</span><h2>One-time link.<br />Fresh credentials.</h2><p>Your new password takes effect immediately and signs out all existing sessions.</p></div></aside>
    </main>
  );
}
