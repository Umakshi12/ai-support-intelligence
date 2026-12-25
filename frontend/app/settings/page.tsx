"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import "./settings.css";

type User = { email: string; role: string; tenant_id: string; mfa_enabled: boolean };

export default function SettingsPage() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(true);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [complete, setComplete] = useState(false);
  const [mfaSecret, setMfaSecret] = useState("");
  const [otpauthUri, setOtpauthUri] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [recoveryCodes, setRecoveryCodes] = useState<string[]>([]);
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");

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


  async function beginMfa() {
    setError(""); setBusy(true);
    try {
      const response = await fetch("/api/backend/api/v1/auth/mfa/enroll", { method: "POST", credentials: "same-origin", cache: "no-store" });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Could not start MFA enrollment.");
      setMfaSecret(body.secret); setOtpauthUri(body.otpauth_uri); setMfaCode("");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not start MFA enrollment."); }
    finally { setBusy(false); }
  }

  async function confirmMfa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setBusy(true);
    try {
      const response = await fetch("/api/session/mfa/enroll/confirm", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: mfaCode }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Could not confirm MFA.");
      setRecoveryCodes(body.recovery_codes || []); setMfaSecret(""); setOtpauthUri(""); setMfaCode("");
      setUser((current) => current ? { ...current, mfa_enabled: true } : current);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not confirm MFA."); }
    finally { setBusy(false); }
  }

  async function disableMfa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setBusy(true);
    try {
      const response = await fetch("/api/session/mfa/disable", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ current_password: disablePassword, code: disableCode }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Could not disable MFA.");
      setUser((current) => current ? { ...current, mfa_enabled: false } : current);
      setDisablePassword(""); setDisableCode(""); setError("MFA settings changed. Your session was revoked; sign in again to continue.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not disable MFA."); }
    finally { setBusy(false); }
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

          <section className="settings-card">
            <p className="settings-kicker">MULTI-FACTOR AUTHENTICATION</p>
            <h2>Authenticator app</h2>
            <p className="settings-copy">Add a time-based one-time password authenticator. Recovery codes are displayed once after enrollment; save them securely.</p>
            {user?.mfa_enabled ? <p className="settings-success"><strong>MFA is enabled for this account.</strong></p> : null}
            {!user?.mfa_enabled && !mfaSecret && <button type="button" onClick={() => void beginMfa()} disabled={busy}>Set up authenticator</button>}
            {mfaSecret && <div className="settings-form">
              <p>Enter this setup key in your authenticator app:</p>
              <code>{mfaSecret}</code>
              <p><a href={otpauthUri}>Open authenticator link</a></p>
              <form onSubmit={confirmMfa}>
                <label>Six-digit authenticator code<input inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={mfaCode} onChange={(event) => setMfaCode(event.target.value)} required /></label>
                <button type="submit" disabled={busy}>{busy ? "Verifying…" : "Confirm and enable MFA"}</button>
              </form>
            </div>}
            {recoveryCodes.length > 0 && <div className="settings-success">
              <strong>Save these recovery codes now. They will not be shown again.</strong>
              <p>Your session was revoked after MFA activation. After saving the codes, sign in again using your authenticator.</p>
              <ul>{recoveryCodes.map((code) => <li key={code}><code>{code}</code></li>)}</ul>
              <button type="button" onClick={() => void navigator.clipboard.writeText(recoveryCodes.join(String.fromCharCode(10)))}>Copy recovery codes</button>
              <button type="button" onClick={() => setRecoveryCodes([])}>I have saved them</button>
            </div>}
            {user?.mfa_enabled && <form className="settings-form" onSubmit={disableMfa}>
              <p>To disable MFA, verify your password and an authenticator or unused recovery code. This revokes existing sessions.</p>
              <label>Current password<input type="password" autoComplete="current-password" value={disablePassword} onChange={(event) => setDisablePassword(event.target.value)} required /></label>
              <label>Authenticator or recovery code<input value={disableCode} onChange={(event) => setDisableCode(event.target.value)} required /></label>
              <button type="submit" disabled={busy}>Disable MFA</button>
            </form>}
          </section>
          <p className="settings-footnote">Email-based password recovery is not configured yet. Contact your workspace administrator if you cannot sign in.</p>
        </div>
      </section>
    </main>
  );
}
