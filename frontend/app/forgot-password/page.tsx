"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch("/api/session/password/forgot", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Could not request password reset.");
      setMessage(body.message || "If an active account matches that address, instructions will be sent.");
      setEmail("");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not request password reset."); }
    finally { setBusy(false); }
  }

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="brand-mark">SI</div>
        <p className="eyebrow">SUPPORT INTELLIGENCE</p>
        <h1>Reset your<br /><span>password.</span></h1>
        <p className="login-copy">Enter your workspace email. If the account exists, reset instructions will be sent.</p>
        <form onSubmit={submit} className="login-form">
          <label>Email address<input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          {error && <p className="error-text">{error}</p>}
          {message && <p className="success-text">{message}</p>}
          <button className="primary-button full-button" disabled={busy}>{busy ? "Requesting…" : "Send reset instructions"}</button>
        </form>
        <p className="login-foot"><Link href="/">Back to sign in</Link></p>
      </section>
      <aside className="login-aside"><div className="aside-content"><span className="aside-kicker">ACCOUNT RECOVERY</span><h2>Secure links.<br />One-time use.</h2><p>Reset links expire after 20 minutes and invalidate previous reset requests.</p></div></aside>
    </main>
  );
}
