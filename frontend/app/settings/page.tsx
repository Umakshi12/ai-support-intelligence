"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import "./settings.css";

type User = { email: string; role: string; tenant_id: string };

export default function SettingsPage() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(true);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [complete, setComplete] = useState(false);

  useEffect(() => {
    let active = true;
    fetch("/api/session/me", { credentials: "same-origin", cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw new Error("Sign in to manage your account security.");
        return response.json() as Promise<User>;
      })
      .then((value) => { if (active) setUser(value); })
      .catch((cause) => { if (active) setError(cause instanceof Error ? cause.message : "Session unavailable."); })
      .finally(() => { if (active) setChecking(false); });
    return () => { active = false; };
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (newPassword !== confirmPassword) {
      setError("The new password and confirmation do not match.");
      return;
    }
    if (newPassword.length < 12) {
      setError("Use at least 12 characters for the new password.");
      return;
    }
    setBusy(true);
    try {
      const response = await fetch("/api/session/change-password", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Could not change password.");
      setComplete(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not change password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="settings-shell">
      <aside className="settings-sidebar">
        <Link href="/" className="settings-brand"><span className="settings-mark">SI</span><span><b>Support Intelligence</b><small>WORKSPACE</small></span></Link>
        <Link href="/" className="settings-nav">Review inbox</Link>
        <Link href="/tickets" className="settings-nav">Ticket queue</Link>
        <Link href="/settings" className="settings-nav active">Account security</Link>
        <div className="settings-sidebar-foot">{user?.email || "Secure workspace"}</div>
      </aside>
      <section className="settings-main">
        <header className="settings-header"><div><p>ACCOUNT / SECURITY</p><h1>Account security</h1></div><Link href="/" className="settings-back">Back to workspace</Link></header>
        <div className="settings-content">
          <section className="settings-card">
            <p className="settings-kicker">PASSWORD</p>
            <h2>Change your password</h2>
            <p className="settings-copy">Confirm your current password and choose a new one with at least 12 characters. Changing your password signs out every active session, including this one.</p>
            {checking ? <p className="settings-muted">Checking secure session…</p> : !user && !complete ? <div className="settings-alert">{error}<p><Link href="/">Return to sign in</Link></p></div> : null}
            {complete ? (
              <div className="settings-success">
                <strong>Password updated successfully.</strong>
                <p>All previous sessions have been revoked. Sign in again with your new password.</p>
                <Link href="/">Continue to sign in</Link>
              </div>
            ) : user ? (
              <form className="settings-form" onSubmit={submit}>
                <label>Current password<input type="password" autoComplete="current-password" required value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label>
                <label>New password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></label>
                <label>Confirm new password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} /></label>
                {error && <p className="settings-alert" role="alert">{error}</p>}
                <button type="submit" disabled={busy}>{busy ? "Updating…" : "Update password"}</button>
              </form>
            ) : null}
          </section>
          <p className="settings-footnote">Email-based password recovery and multi-factor authentication are not configured yet. Contact your workspace administrator if you cannot sign in.</p>
        </div>
      </section>
    </main>
  );
}
