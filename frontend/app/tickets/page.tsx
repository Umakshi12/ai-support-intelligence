"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import "./tickets.css";

type User = { id: string; email: string; role: "admin" | "reviewer" | "agent"; tenant_id: string };
type Priority = "low" | "normal" | "high" | "urgent";
type TicketStatus = "received" | "validated" | "queued_for_analysis" | "in_review" | "approved" | "rejected" | "resolved" | "escalated";
type Ticket = {
  ticket_id: string;
  subject: string;
  description: string;
  source: "manual" | "email" | "api" | "csv";
  status: TicketStatus;
  priority: Priority;
  assignee_user_id: string | null;
  human_approval_required: boolean;
  created_at: string;
  updated_at: string;
};
type Assignee = { id: string; email: string; role: string };
type TicketEvent = {
  event_id: string;
  event_type: string;
  actor_user_id: string;
  previous_status: string | null;
  new_status: string;
  reason: string | null;
  details: { before?: Record<string, unknown>; after?: Record<string, unknown> } | null;
  created_at: string;
};

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const target = path.startsWith("/api/v1/") ? `/api/backend${path}` : path;
  const response = await fetch(target, {
    ...init,
    credentials: "same-origin",
    cache: "no-store",
    headers: {
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...init.headers,
    },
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

function when(value: string) {
  return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export default function TicketsPage() {
  const [user, setUser] = useState<User | null>(null);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [assignees, setAssignees] = useState<Assignee[]>([]);
  const [events, setEvents] = useState<TicketEvent[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [filter, setFilter] = useState<"all" | TicketStatus>("all");
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<Priority>("normal");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadTickets = useCallback(async () => {
    const result = await api<{ items: Ticket[] }>("/api/v1/tickets?limit=100");
    setTickets(result.items);
    return result.items;
  }, []);

  const loadAssignees = useCallback(async () => {
    const result = await api<{ items: Assignee[] }>("/api/v1/tickets/assignees");
    setAssignees(result.items);
  }, []);

  const openTicket = useCallback(async (ticketId: string) => {
    const result = await api<{ items: TicketEvent[] }>(`/api/v1/tickets/${ticketId}/events`);
    setSelectedId(ticketId);
    setEvents(result.items);
  }, []);

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const current = await api<User>("/api/session/me");
        if (!active) return;
        if (current.role === "agent") throw new Error("Reviewer or administrator access is required to manage tickets.");
        setUser(current);
        const [rows] = await Promise.all([loadTickets(), loadAssignees()]);
        if (active && rows.length) await openTicket(rows[0].ticket_id);
      } catch (cause) {
        if (active) setError(cause instanceof Error ? cause.message : "Sign in to access tickets.");
      }
    })();
    return () => { active = false; };
  }, [loadAssignees, loadTickets, openTicket]);

  const selected = tickets.find((ticket) => ticket.ticket_id === selectedId) ?? null;
  const visible = useMemo(
    () => tickets.filter((ticket) => filter === "all" || ticket.status === filter),
    [tickets, filter],
  );

  async function createTicket(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const created = await api<Ticket>("/api/v1/tickets", {
        method: "POST",
        body: JSON.stringify({ subject, description, source: "manual", priority }),
      });
      const rows = await loadTickets();
      setSelectedId(created.ticket_id);
      await openTicket(created.ticket_id);
      setSubject(""); setDescription(""); setPriority("normal");
      setNotice(`Created ${created.ticket_id}. Human review is still required.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not create ticket.");
    } finally { setBusy(false); }
  }

  async function updateTriage(nextPriority: Priority, nextAssignee: string) {
    if (!selected) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Ticket>(`/api/v1/tickets/${selected.ticket_id}/triage`, {
        method: "PATCH",
        body: JSON.stringify({
          priority: nextPriority,
          assignee_user_id: nextAssignee || null,
          reason: "Updated from the ticket workspace",
        }),
      });
      await loadTickets();
      await openTicket(selected.ticket_id);
      setNotice("Ticket triage updated and recorded in its history.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not update ticket triage.");
    } finally { setBusy(false); }
  }

  if (!user) {
    return <main className="tickets-login"><div className="tickets-login-card"><span className="tickets-mark">SI</span><p className="tickets-eyebrow">TICKET OPERATIONS</p><h1>Sign in to manage tickets.</h1><p>{error || "Checking your secure workspace session…"}</p><Link href="/">Go to sign in <span>→</span></Link></div></main>;
  }

  return (
    <main className="tickets-shell">
      <aside className="tickets-sidebar">
        <Link href="/" className="tickets-brand"><span className="tickets-mark">SI</span><span><b>Support Intelligence</b><small>WORKSPACE</small></span></Link>
        <Link href="/" className="tickets-nav">▤ Review inbox</Link>
        <Link href="/tickets" className="tickets-nav active">▣ Tickets</Link>
        <Link href="/settings" className="tickets-nav">⚙ Account security</Link>
        {user.role === "admin" && <Link href="/" className="tickets-nav">♙ Team members</Link>}
        <div className="tickets-sidebar-foot"><span className="online-dot" /> Secure session <small>{user.email}</small></div>
      </aside>
      <section className="tickets-main">
        <header className="tickets-topbar"><div><p className="tickets-eyebrow">SUPPORT OPERATIONS / INTAKE</p><h1>Ticket queue</h1></div><span className="tickets-secure">● Tenant-isolated</span></header>
        <div className="tickets-content">
          <section className="tickets-create">
            <div><p className="tickets-eyebrow">NEW REQUEST</p><h2>Create a support ticket</h2><p>Every ticket remains in the human review workflow.</p></div>
            <form onSubmit={createTicket}>
              <label>Subject<input value={subject} onChange={(event) => setSubject(event.target.value)} minLength={5} maxLength={200} required placeholder="Short issue summary" /></label>
              <label>Description<textarea value={description} onChange={(event) => setDescription(event.target.value)} minLength={10} maxLength={5000} required placeholder="Describe the customer issue…" /></label>
              <label>Priority<select value={priority} onChange={(event) => setPriority(event.target.value as Priority)}><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select></label>
              <button disabled={busy}>{busy ? "Saving…" : "Create ticket"}</button>
            </form>
          </section>
          <div className="tickets-grid">
            <section className="tickets-list-panel">
              <div className="tickets-panel-head"><div><h2>All tickets</h2><p>{tickets.length} total · {tickets.filter((ticket) => ticket.status !== "resolved").length} open</p></div><button onClick={() => void loadTickets()} disabled={busy}>↻ Refresh</button></div>
              <div className="tickets-filters"><button className={filter === "all" ? "selected" : ""} onClick={() => setFilter("all")}>All</button>{(["received", "in_review", "escalated", "resolved"] as const).map((value) => <button key={value} className={filter === value ? "selected" : ""} onClick={() => setFilter(value)}>{value.replace("_", " ")}</button>)}</div>
              <div className="tickets-rows">{visible.map((ticket) => <button key={ticket.ticket_id} onClick={() => void openTicket(ticket.ticket_id)} className={selectedId === ticket.ticket_id ? "ticket-row active" : "ticket-row"}><div><b>{ticket.ticket_id}</b><span className={`priority-chip ${ticket.priority}`}>{ticket.priority}</span></div><strong>{ticket.subject}</strong><p>{ticket.description}</p><footer><span>{ticket.status.replaceAll("_", " ")}</span><time>{when(ticket.created_at)}</time></footer></button>)}{!visible.length && <div className="tickets-empty">No tickets in this filter.</div>}</div>
            </section>
            <section className="ticket-detail-panel">
              {selected ? <>
                <div className="ticket-detail-head"><div><span>{selected.ticket_id} · {selected.source}</span><h2>{selected.subject}</h2><p>Created {when(selected.created_at)}</p></div><span className={`priority-chip ${selected.priority}`}>{selected.priority}</span></div>
                <div className="ticket-description"><span>CUSTOMER DESCRIPTION</span><p>{selected.description}</p></div>
                <div className="ticket-triage-form">
                  <label>Priority<select disabled={busy} value={selected.priority} onChange={(event) => void updateTriage(event.target.value as Priority, selected.assignee_user_id || "")}><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select></label>
                  <label>Assigned to<select disabled={busy} value={selected.assignee_user_id || ""} onChange={(event) => void updateTriage(selected.priority, event.target.value)}><option value="">Unassigned</option>{assignees.map((member) => <option key={member.id} value={member.id}>{member.email} · {member.role}</option>)}</select></label>
                </div>
                <div className="ticket-approval-note"><b>Human approval required</b><span>This ticket workflow does not send customer messages. Triage changes are recorded in the event history.</span></div>
                <div className="ticket-history"><div><h3>Activity history</h3><span>{events.length} events</span></div>{events.map((event) => <article key={event.event_id}><b>{event.event_type.replaceAll("_", " ")}</b><time>{when(event.created_at)}</time><p>{event.reason || (event.details ? JSON.stringify(event.details) : `Status: ${event.previous_status || "new"} → ${event.new_status}`)}</p></article>)}</div>
              </> : <div className="tickets-empty">Select a ticket to inspect its details.</div>}
            </section>
          </div>
          {(error || notice) && <div className={error ? "tickets-toast error" : "tickets-toast"}>{error || notice}<button onClick={() => { setError(""); setNotice(""); }}>×</button></div>}
        </div>
      </section>
    </main>
  );
}
