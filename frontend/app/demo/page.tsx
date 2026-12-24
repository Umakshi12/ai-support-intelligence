"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import "./demo.css";

type Status = "Needs review" | "Approved" | "Escalated";
type Ticket = {
  id: string;
  customer: string;
  initials: string;
  subject: string;
  preview: string;
  channel: string;
  priority: "Low" | "Normal" | "High" | "Urgent";
  assignee: string;
  status: Status;
  time: string;
  question: string;
  answer: string;
  evidence: { title: string; meta: string; quote: string }[];
};

const seedTickets: Ticket[] = [
  {
    id: "TKT-1048", customer: "Maya Patel", initials: "MP",
    subject: "Refund not received after cancellation",
    preview: "I cancelled my plan last week but the refund hasn't arrived...",
    channel: "Email", priority: "High", assignee: "Aisha Khan", status: "Needs review", time: "8 min ago",
    question: "I cancelled my annual subscription last week. The confirmation says a refund was initiated, but I still don't see it in my bank account. How long should this take?",
    answer: "Your refund is initiated to the original payment method and is typically processed within 5 business days. Your bank may need additional time to post the credit. If it has not appeared after that window, reply here and our billing team can investigate.",
    evidence: [
      { title: "Billing & refunds policy", meta: "Help Centre · Section 4.2 · 98% match", quote: "Approved refunds are returned to the original payment method within 5 business days. Bank posting times may vary by provider." },
      { title: "Cancellation workflow", meta: "Internal SOP · Section 2 · 94% match", quote: "If a refund is not visible after the processing window, the billing team should verify the transaction reference before escalating to the payment provider." },
    ],
  },
  {
    id: "TKT-1047", customer: "Daniel Kim", initials: "DK",
    subject: "Cannot invite a new workspace member",
    preview: "The invite button gives me an error when I add...",
    channel: "Web form", priority: "Normal", assignee: "Unassigned", status: "Needs review", time: "21 min ago",
    question: "I am an admin but cannot invite a new member to our workspace. The invite button returns an error.",
    answer: "Please confirm that the email address is not already associated with another workspace account. If the issue continues, share the exact error message with us so we can check the invitation logs.",
    evidence: [
      { title: "Workspace member management", meta: "Product guide · Section 3 · 96% match", quote: "Only workspace administrators can create invitations. An email address must not already be registered to another account." },
    ],
  },
  {
    id: "TKT-1046", customer: "Aarav Mehta", initials: "AM",
    subject: "Request to delete account data",
    preview: "Please remove all information associated with...",
    channel: "Email", priority: "High", assignee: "Aisha Khan", status: "Escalated", time: "46 min ago",
    question: "Please delete all personal information associated with my account and confirm when it is complete.",
    answer: "This request needs review by our privacy team. I have flagged it for a specialist and won't confirm deletion until the request and account ownership have been verified.",
    evidence: [
      { title: "Privacy request handling", meta: "Compliance SOP · Section 1 · 99% match", quote: "Data deletion requests must be verified and handled by the privacy operations team. Support agents must not confirm completion before the deletion workflow is finished." },
    ],
  },
  {
    id: "TKT-1045", customer: "Sofia Garcia", initials: "SG",
    subject: "Where can I download monthly invoices?",
    preview: "Our finance team needs copies of the last three...",
    channel: "Chat", priority: "Low", assignee: "Rohan Mehta", status: "Approved", time: "1 hr ago",
    question: "Where can I download the last three monthly invoices?",
    answer: "Open Settings, select Billing, then choose Invoices. You can download each invoice as a PDF from the invoice history.",
    evidence: [
      { title: "Billing portal guide", meta: "Help Centre · Section 2 · 97% match", quote: "Workspace administrators can access invoice history under Settings → Billing → Invoices and download individual invoices as PDF files." },
    ],
  },
];

export default function DemoWorkspace() {
  const [tickets, setTickets] = useState(seedTickets);
  const [selectedId, setSelectedId] = useState("TKT-1048");
  const [filter, setFilter] = useState<"All" | Status>("All");
  const [answer, setAnswer] = useState(seedTickets[0].answer);
  const selected = tickets.find((ticket) => ticket.id === selectedId) ?? tickets[0];
  const visible = useMemo(
    () => tickets.filter((ticket) => filter === "All" || ticket.status === filter),
    [tickets, filter],
  );

  function selectTicket(ticket: Ticket) {
    setSelectedId(ticket.id);
    setAnswer(ticket.answer);
  }


  function updateTriage(priority: Ticket["priority"], assignee: string) {
    setTickets((current) => current.map((ticket) =>
      ticket.id === selected.id ? { ...ticket, priority, assignee } : ticket,
    ));
  }

  function decide(status: Status) {
    setTickets((current) => current.map((ticket) =>
      ticket.id === selected.id ? { ...ticket, status } : ticket,
    ));
  }

  return (
    <main className="demo-shell">
      <aside className="demo-sidebar">
        <Link href="/" className="demo-brand"><span className="demo-logo">SI</span><span><b>Support Intelligence</b><small>REVIEW WORKSPACE</small></span></Link>
        <div className="demo-nav-label">WORKSPACE</div>
        <div className="demo-nav active"><span>▤</span> Review inbox <b>{tickets.filter((t) => t.status === "Needs review").length}</b></div>
        <div className="demo-nav"><span>◫</span> Knowledge sources</div>
        <div className="demo-nav"><span>♙</span> Team members</div>
        <div className="demo-sidebar-bottom"><i /> Demo environment<br /><small>Local sample data only</small></div>
      </aside>

      <section className="demo-main">
        <header className="demo-topbar">
          <div><p>SUPPORT OPERATIONS / REVIEW</p><h1>Review inbox</h1></div>
          <div className="demo-top-actions"><span className="demo-pill">● Demo data</span><Link href="/" className="demo-exit">Exit preview ↗</Link></div>
        </header>

        <div className="demo-content">
          <section className="demo-metrics">
            <article><span>OPEN FOR REVIEW</span><strong>{tickets.filter((t) => t.status === "Needs review").length.toString().padStart(2, "0")}</strong><small>Awaiting reviewer decision</small></article>
            <article><span>APPROVED TODAY</span><strong>{tickets.filter((t) => t.status === "Approved").length.toString().padStart(2, "0")}</strong><small>Human-approved drafts</small></article>
            <article><span>ESCALATED</span><strong>{tickets.filter((t) => t.status === "Escalated").length.toString().padStart(2, "0")}</strong><small>Requires specialist attention</small></article>
            <article><span>MESSAGES SENT</span><strong>00</strong><small>Delivery is disabled</small></article>
          </section>

          <div className="demo-work-grid">
            <section className="demo-inbox">
              <div className="demo-panel-heading"><div><h2>Incoming tickets</h2><p>AI-assisted drafts ready for human review</p></div><span>{visible.length} tickets</span></div>
              <div className="demo-filters">{(["All", "Needs review", "Approved", "Escalated"] as const).map((item) => <button key={item} className={filter === item ? "selected" : ""} onClick={() => setFilter(item)}>{item}</button>)}</div>
              <div className="demo-ticket-list">
                {visible.map((ticket) => <button key={ticket.id} className={selected.id === ticket.id ? "demo-ticket selected" : "demo-ticket"} onClick={() => selectTicket(ticket)}>
                  <div className="demo-ticket-line"><b>{ticket.id}</b><time>{ticket.time}</time></div>
                  <strong>{ticket.subject}</strong><p>{ticket.preview}</p>
                  <div className="demo-ticket-meta"><span>{ticket.customer}</span><span className={"demo-priority priority-"+ticket.priority.toLowerCase()}>{ticket.priority}</span><span className={"demo-status "+(ticket.status === "Needs review" ? "needs" : ticket.status === "Approved" ? "approved" : "escalated")}>{ticket.status}</span></div>
                </button>)}
                {!visible.length && <div className="demo-empty">No tickets in this filter.</div>}
              </div>
            </section>

            <section className="demo-detail">
              <div className="demo-detail-heading"><div><span className="demo-ticket-id">{selected.id} · {selected.channel}</span><h2>{selected.subject}</h2><p>From {selected.customer} · {selected.time} · {selected.assignee === "Unassigned" ? "Not assigned" : "Assigned to " + selected.assignee}</p></div><span className={"demo-status "+(selected.status === "Needs review" ? "needs" : selected.status === "Approved" ? "approved" : "escalated")}>{selected.status}</span></div>
              <div className="demo-triage">
                <label>Priority
                  <select value={selected.priority} onChange={(event) => updateTriage(event.target.value as Ticket["priority"], selected.assignee)}>
                    {(["Low", "Normal", "High", "Urgent"] as const).map((value) => <option key={value}>{value}</option>)}
                  </select>
                </label>
                <label>Assigned to
                  <select value={selected.assignee} onChange={(event) => updateTriage(selected.priority, event.target.value)}>
                    {(["Unassigned", "Aisha Khan", "Rohan Mehta", "Priya Singh"] as const).map((value) => <option key={value}>{value}</option>)}
                  </select>
                </label>
                <span>Demo-only triage · not saved to a server</span>
              </div>
              <div className="demo-question"><span>CUSTOMER MESSAGE</span><p>{selected.question}</p></div>
              <div className="demo-section-head"><div><span>AI-GENERATED RESPONSE</span><small>Review and edit before approving</small></div><span className="demo-evidence-ok">● Evidence linked</span></div>
              <textarea value={answer} onChange={(event) => setAnswer(event.target.value)} disabled={selected.status !== "Needs review"} />
              <div className="demo-answer-foot"><span>{answer.length} characters</span><button onClick={() => setAnswer(selected.answer)}>Reset draft</button></div>

              <div className="demo-evidence">
                <div className="demo-section-head"><div><span>SUPPORTING EVIDENCE</span><small>Retrieved from approved knowledge sources</small></div><b>{selected.evidence.length} sources</b></div>
                {selected.evidence.map((item) => <article key={item.title}><div><strong>{item.title}</strong><small>{item.meta}</small></div><p>“{item.quote}”</p></article>)}
              </div>

              <div className="demo-review-note"><b>Human approval required</b><span>Approving this draft records a reviewer decision only. No customer message will be sent.</span></div>
              <div className="demo-decision">
                <button className="demo-reject" onClick={() => decide("Escalated")} disabled={selected.status !== "Needs review"}>Escalate</button>
                <button className="demo-approve" onClick={() => decide("Approved")} disabled={selected.status !== "Needs review"}>Approve draft <span>→</span></button>
              </div>
            </section>
          </div>
          <footer className="demo-footer">AI SUPPORT INTELLIGENCE <span>Fictional sample tickets · Changes stay in this browser session · No integrations connected</span></footer>
        </div>
      </section>
    </main>
  );
}
