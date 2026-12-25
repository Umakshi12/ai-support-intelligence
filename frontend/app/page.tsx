"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

type User = { id: string; email: string; role: string; tenant_id: string };
type Member = { id: string; email: string; role: "admin" | "reviewer" | "agent"; is_active: boolean; created_at: string };
type Invitation = { id: string; email: string; role: string; expires_at: string; invitation_token: string; delivery_status: "not_sent" };
type Draft = {
  id: string;
  query: string;
  answer: string;
  evidence_status: "supported" | "insufficient";
  review_status: "pending_review" | "approved" | "rejected";
  escalation_required: boolean;
  created_at: string;
  updated_at: string;
};
type Citation = { source_name?: string; source_id?: string; chunk_index?: number; char_start?: number; char_end?: number; chunk_id?: string };
type Evidence = { text?: string; source_name?: string; chunk_index?: number; char_start?: number; char_end?: number; chunk_id?: string };
type DraftDetail = Draft & {
  original_answer: string;
  citations: Citation[];
  evidence_snapshot: Evidence[];
  escalation_reason?: string | null;
  generation_provider?: string;
  generation_model?: string;
  retrieval_strategy?: string;
};
type AuditEvent = { id: string; event_type: string; actor_user_id: string; created_at: string; content_snapshot: string; metadata?: Record<string, unknown> };

async function request<T>(path: string, _sessionMarker: string, init: RequestInit = {}): Promise<T> {
  const target = path.startsWith("/api/v1/") ? `/api/backend${path}` : path;
  const response = await fetch(target, {
    ...init,
    credentials: "same-origin",
    headers: {
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...init.headers,
    },
    cache: "no-store",
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

function dateLabel(value: string) {
  return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export default function Home() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaChallenge, setMfaChallenge] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState<DraftDetail | null>(null);
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [filter, setFilter] = useState<"all" | "pending_review" | "approved" | "rejected">("all");
  const [section, setSection] = useState<"reviews" | "members">("reviews");
  const [members, setMembers] = useState<Member[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<"agent" | "reviewer" | "admin">("agent");
  const [createdInvite, setCreatedInvite] = useState<Invitation | null>(null);

  const loadDrafts = useCallback(async (activeToken: string) => {
    const result = await request<{ items: Draft[] }>("/api/v1/reviews/drafts", activeToken);
    setDrafts(result.items);
    return result.items;
  }, []);

  const openDraft = useCallback(async (id: string, activeToken: string) => {
    const [draft, history] = await Promise.all([
      request<DraftDetail>(`/api/v1/reviews/drafts/${id}`, activeToken),
      request<{ items: AuditEvent[] }>(`/api/v1/reviews/drafts/${id}/events`, activeToken),
    ]);
    setSelectedId(id);
    setDetail(draft);
    setAnswer(draft.answer);
    setEvents(history.items);
  }, []);

  const establishSession = useCallback(async (activeToken: string) => {
    const current = await request<User>("/api/session/me", activeToken);
    if (current.role === "agent") throw new Error("Reviewer or administrator access is required.");
    setToken(activeToken);
    setUser(current);
    const rows = await loadDrafts(activeToken);
    if (rows.length) await openDraft(rows[0].id, activeToken);
  }, [loadDrafts, openDraft]);

  useEffect(() => {
    void establishSession("cookie-session").catch(() => {
      setToken("");
      setUser(null);
    });
  }, [establishSession]);

  const loadMembers = useCallback(async (activeToken: string) => {
    const rows = await request<Member[]>("/api/v1/users", activeToken);
    setMembers(rows);
    return rows;
  }, []);

  const filteredDrafts = useMemo(
    () => drafts.filter((item) => filter === "all" || item.review_status === filter),
    [drafts, filter],
  );

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await request<{ user?: User; requires_mfa?: boolean; challenge_token?: string }>("/api/session/login", "", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      if (result.requires_mfa && result.challenge_token) {
        setMfaChallenge(result.challenge_token);
        setPassword("");
        setNotice("Password accepted. Enter your authenticator code or a recovery code.");
        return;
      }
      await establishSession("cookie-session");
      setPassword("");
      setMfaChallenge("");
      setMfaCode("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  }

  async function verifyMfa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!mfaChallenge) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await request("/api/session/mfa/verify", "", {
        method: "POST",
        body: JSON.stringify({ challenge_token: mfaChallenge, code: mfaCode }),
      });
      setMfaChallenge(""); setMfaCode("");
      await establishSession("cookie-session");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "MFA verification failed.");
    } finally { setBusy(false); }
  }

  async function createInvitation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice(""); setCreatedInvite(null);
    try {
      const result = await request<Invitation>("/api/v1/users/invitations", token, { method: "POST", body: JSON.stringify({ email: inviteEmail, role: inviteRole }) });
      setCreatedInvite(result); setInviteEmail(""); await loadMembers(token);
      setNotice("Invitation created. Delivery is not configured; share the token securely.");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not create invitation."); }
    finally { setBusy(false); }
  }

  async function updateMember(member: Member, patch: { role?: Member["role"]; is_active?: boolean }) {
    setBusy(true); setError(""); setNotice("");
    try {
      const path = patch.role ? `/api/v1/users/${member.id}/role` : `/api/v1/users/${member.id}/status`;
      await request<Member>(path, token, { method: "PATCH", body: JSON.stringify(patch.role ? { role: patch.role } : { is_active: patch.is_active }) });
      await loadMembers(token); setNotice(`Updated ${member.email}.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Member update failed."); }
    finally { setBusy(false); }
  }

  async function refreshSelected() {
    if (!token || !selectedId) return;
    await loadDrafts(token);
    await openDraft(selectedId, token);
  }

  async function saveDraft() {
    if (!detail) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await request(`/api/v1/reviews/drafts/${detail.id}`, token, {
        method: "PATCH", body: JSON.stringify({ answer }),
      });
      await refreshSelected();
      setNotice("Draft changes saved.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save draft.");
    } finally { setBusy(false); }
  }

  async function decide(action: "approve" | "reject") {
    if (!detail) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await request(`/api/v1/reviews/drafts/${detail.id}/${action}`, token, {
        method: "POST", body: JSON.stringify({ reason: "" }),
      });
      await refreshSelected();
      setNotice(action === "approve" ? "Draft approved. No customer message was sent." : "Draft rejected.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Review action failed.");
    } finally { setBusy(false); }
  }

  async function signOut() {
    try {
      await request("/api/session/logout", token, { method: "POST" });
    } catch {
      // Clear local UI state even if the backend cannot be reached.
    } finally {
      setToken(""); setUser(null); setDrafts([]); setDetail(null); setEvents([]); setSelectedId("");
    }
  }

  if (!user) {
    return (
      <main className="login-shell">
        <section className="login-card">
          <div className="brand-mark">SI</div>
          <p className="eyebrow">SUPPORT INTELLIGENCE</p>
          <h1>Review with<br /><span>confidence.</span></h1>
          <p className="login-copy">Sign in to inspect evidence, refine AI-assisted replies and make the final review decision.</p>
          {mfaChallenge ? (
            <form onSubmit={verifyMfa} className="login-form">
              <p className="login-copy">Two-factor verification is required. Enter a six-digit authenticator code or one unused recovery code.</p>
              <label>Authenticator or recovery code<input inputMode="text" autoComplete="one-time-code" value={mfaCode} onChange={(e) => setMfaCode(e.target.value)} required /></label>
              {error && <p className="error-text">{error}</p>}
              <button className="primary-button full-button" disabled={busy}>{busy ? "Verifying…" : "Verify and sign in"}</button>
              <button type="button" className="secondary-button" disabled={busy} onClick={() => { setMfaChallenge(""); setMfaCode(""); setError(""); setNotice(""); }}>Back to password sign in</button>
            </form>
          ) : (
            <form onSubmit={signIn} className="login-form">
              <label>Email address<input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
              <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
              {error && <p className="error-text">{error}</p>}
              <button className="primary-button full-button" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
            </form>
          )}
          <p className="login-foot">Access is managed by your workspace administrator.</p>
          <p className="login-foot"><Link href="/forgot-password">Forgot your password?</Link></p>
          <Link className="demo-entry-link" href="/demo">Explore the interactive demo <span>→</span></Link>
        </section>
        <aside className="login-aside"><div className="orb orb-one" /><div className="orb orb-two" /><div className="aside-content"><span className="aside-kicker">HUMAN IN THE LOOP</span><h2>Evidence first.<br />Every decision traceable.</h2><p>One workspace for grounded answers, reviewer judgement and accountable outcomes.</p><div className="aside-rule" /><span className="aside-caption">AI-assisted · Human-approved · Audit-ready</span></div></aside>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand"><div className="brand-mark small">SI</div><div><strong>Support Intelligence</strong><span>REVIEW WORKSPACE</span></div></div>
        <div className="nav-label">WORKSPACE</div>
        <button className={section === "reviews" ? "nav-item active" : "nav-item"} onClick={() => setSection("reviews")}><span className="nav-icon">▤</span> Review inbox <span className="nav-count">{drafts.filter((d) => d.review_status === "pending_review").length}</span></button>
        <Link className="nav-item" href="/tickets"><span className="nav-icon">▣</span> Ticket queue</Link>
        <Link className="nav-item" href="/settings"><span className="nav-icon">⚙</span> Account security</Link>
        {user.role === "admin" && <button className={section === "members" ? "nav-item active" : "nav-item"} onClick={() => { setSection("members"); void loadMembers(token).catch((cause) => setError(cause instanceof Error ? cause.message : "Could not load members.")); }}><span className="nav-icon">♙</span> Team members</button>}
        <div className="sidebar-bottom"><div className="connection"><span className="status-dot" /> API connected</div><div className="user-block"><div className="avatar">{user.email.slice(0, 1).toUpperCase()}</div><div className="user-meta"><strong>{user.email}</strong><span>{user.role} · {user.tenant_id}</span></div><button className="signout" onClick={signOut} title="Sign out">↗</button></div></div>
      </aside>

      <section className="workspace">
        <header className="topbar"><div><p className="eyebrow">SUPPORT OPERATIONS / {section === "reviews" ? "REVIEW" : "ADMINISTRATION"}</p><h1>{section === "reviews" ? "Review inbox" : "Team members"}</h1></div><div className="topbar-right"><span className="secure-pill"><span className="status-dot" /> Secure session</span><button className="refresh-button" onClick={() => section === "reviews" ? void loadDrafts(token) : void loadMembers(token)}>↻ Refresh</button></div></header>
        {section === "members" && user.role === "admin" ? <section className="members-workspace">
          <div className="members-intro"><div><h2>Workspace access</h2><p>Manage roles and account access for this tenant. Changes are enforced by the API.</p></div><span className="queue-total">{members.length} users</span></div>
          <form className="invite-card" onSubmit={createInvitation}><div><span className="section-label">INVITE A TEAM MEMBER</span><p className="section-subtitle">Invitations expire after 48 hours. Email delivery is not configured.</p></div><div className="invite-fields"><label>Email address<input type="email" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} placeholder="teammate@company.com" required /></label><label>Role<select value={inviteRole} onChange={(e) => setInviteRole(e.target.value as typeof inviteRole)}><option value="agent">Agent</option><option value="reviewer">Reviewer</option><option value="admin">Administrator</option></select></label><button className="primary-button" disabled={busy}>Create invitation</button></div>{createdInvite && <div className="invite-result"><strong>Invitation token (shown once)</strong><code>{createdInvite.invitation_token}</code><span>Expires {dateLabel(createdInvite.expires_at)} · delivery: not sent</span><button type="button" className="secondary-button" onClick={() => void navigator.clipboard.writeText(createdInvite.invitation_token)}>Copy token</button></div>}</form>
          <div className="members-card"><div className="members-card-head"><div><h2>People</h2><p>Only administrators can change roles or deactivate accounts.</p></div><span className="section-label">{members.filter((m) => m.is_active).length} ACTIVE</span></div>{members.length ? <div className="member-list">{members.map((member) => <article className="member-row" key={member.id}><div className="member-identity"><div className="avatar member-avatar">{member.email.slice(0,1).toUpperCase()}</div><div><strong>{member.email}</strong><span>Added {dateLabel(member.created_at)}</span></div></div><span className={member.is_active ? "member-status active" : "member-status inactive"}>{member.is_active ? "Active" : "Inactive"}</span><select aria-label={`Role for ${member.email}`} value={member.role} disabled={busy} onChange={(e) => void updateMember(member, { role: e.target.value as Member["role"] })}><option value="agent">Agent</option><option value="reviewer">Reviewer</option><option value="admin">Administrator</option></select><button className={member.is_active ? "member-toggle deactivate" : "member-toggle"} disabled={busy || member.id === user.id} onClick={() => void updateMember(member, { is_active: !member.is_active })}>{member.is_active ? "Deactivate" : "Activate"}</button></article>)}</div> : <div className="empty-state">No members found.</div>}</div>
        </section> : <div className="content-grid">
          <section className="queue-panel">
            <div className="queue-head"><div><h2>Response drafts</h2><p>{drafts.length} total · {drafts.filter((d) => d.review_status === "pending_review").length} awaiting review</p></div><span className="queue-total">{filteredDrafts.length}</span></div>
            <div className="filter-row">{(["all", "pending_review", "approved", "rejected"] as const).map((value) => <button key={value} onClick={() => setFilter(value)} className={filter === value ? "filter active-filter" : "filter"}>{value === "all" ? "All" : value === "pending_review" ? "Pending" : value[0].toUpperCase() + value.slice(1)}</button>)}</div>
            <div className="draft-list">
              {filteredDrafts.map((draft) => <button key={draft.id} className={selectedId === draft.id ? "draft-row selected" : "draft-row"} onClick={() => openDraft(draft.id, token)}>
                <div className="draft-row-top"><span className={draft.review_status === "pending_review" ? "state-dot pending" : draft.review_status === "approved" ? "state-dot approved" : "state-dot rejected"} /> <span>{draft.review_status.replace("_", " ")}</span><time>{dateLabel(draft.created_at)}</time></div>
                <strong>{draft.query}</strong><p>{draft.answer}</p>
                <div className="draft-tags"><span className={draft.evidence_status === "supported" ? "tag supported" : "tag insufficient"}>{draft.evidence_status === "supported" ? "Evidence supported" : "Evidence insufficient"}</span>{draft.escalation_required && <span className="tag escalation">Escalation</span>}</div>
              </button>)}
              {!filteredDrafts.length && <div className="empty-state"><span>◇</span><strong>No drafts in this view</strong><p>New generated responses will appear here.</p></div>}
            </div>
          </section>

          <section className="detail-panel">
            {detail ? <>
              <div className="detail-head"><div><p className="eyebrow">DRAFT DETAIL / {detail.id.slice(0, 8)}</p><h2>Review response</h2></div><span className={detail.review_status === "pending_review" ? "status-chip pending-chip" : detail.review_status === "approved" ? "status-chip approved-chip" : "status-chip rejected-chip"}>{detail.review_status.replace("_", " ")}</span></div>
              <div className="customer-query"><span className="section-label">CUSTOMER QUESTION</span><p>{detail.query}</p></div>
              <div className="answer-section"><div className="section-heading"><span className="section-label">PROPOSED RESPONSE</span>{detail.review_status === "pending_review" && <span className="edit-hint">Editable before decision</span>}</div><textarea value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={detail.review_status !== "pending_review"} maxLength={5000} /><div className="answer-footer"><span>{answer.length} / 5,000 characters</span>{detail.review_status === "pending_review" && <button className="secondary-button" disabled={busy || answer.trim() === detail.answer} onClick={saveDraft}>Save changes</button>}</div></div>
              {detail.escalation_required && <div className="warning-panel"><strong>Escalation required</strong><p>{detail.escalation_reason || "This response requires additional human attention."}</p></div>}
              <div className="evidence-section"><div className="section-heading"><div><span className="section-label">EVIDENCE</span><p className="section-subtitle">Retrieved source material attached to this draft</p></div><span className={detail.evidence_status === "supported" ? "tag supported" : "tag insufficient"}>{detail.evidence_status}</span></div>
                {detail.evidence_snapshot?.length ? detail.evidence_snapshot.map((item, index) => <article className="evidence-card" key={item.chunk_id || index}><div className="evidence-meta"><strong>{item.source_name || "Knowledge source"}</strong><span>Chunk {item.chunk_index ?? index + 1}{item.char_start !== undefined ? ` · chars ${item.char_start}-${item.char_end}` : ""}</span></div><p>{item.text || "Evidence text not available."}</p></article>) : <div className="empty-evidence">No evidence snapshot was attached to this draft.</div>}
              </div>
              <div className="history-section"><span className="section-label">REVIEW HISTORY</span>{events.length ? <div className="timeline">{events.map((event) => <div className="timeline-item" key={event.id}><span className="timeline-dot" /><div><strong>{event.event_type}</strong><time>{dateLabel(event.created_at)}</time><p>Reviewer {event.actor_user_id.slice(0, 8)}</p></div></div>)}</div> : <p className="section-subtitle">No review events recorded yet.</p>}</div>
              {detail.review_status === "pending_review" && <div className="decision-bar"><p>Approval records the exact response text. <strong>It does not send a customer message.</strong></p><div><button className="reject-button" disabled={busy} onClick={() => decide("reject")}>Reject</button><button className="approve-button" disabled={busy || detail.evidence_status !== "supported" || detail.escalation_required || !detail.citations?.length} onClick={() => decide("approve")}>{busy ? "Working…" : "Approve response"}</button></div></div>}
            </> : <div className="empty-detail"><div className="empty-detail-icon">↖</div><h2>Select a draft to review</h2><p>Choose a response from the inbox to inspect its evidence and review history.</p></div>}
            {(error || notice) && <div className={error ? "toast error-toast" : "toast success-toast"}>{error || notice}<button onClick={() => { setError(""); setNotice(""); }}>×</button></div>}
          </section>
        </div>}
      </section>
    </main>
  );
}
