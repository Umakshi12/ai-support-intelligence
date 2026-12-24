# Frontend - Support Intelligence Review Workspace

The reviewer/admin application is implemented with Next.js 15, React 19 and TypeScript.

## Screens
- Secure sign-in through same-origin Next.js session routes.
- Reviewer inbox with pending, approved and rejected filters.
- Draft detail with customer query, editable AI response, retrieved evidence and citation metadata.
- Human approve/reject actions and review audit history.
- Admin team screen for member listing, invitations, role changes and account activation.
- Authenticated ticket queue for ticket creation, priority, same-tenant assignment, triage history and filters.
- Interactive `/demo` workspace with fictional tickets. Demo actions update local component state only and do not call the backend or send messages.

## Run locally

Terminal 1 - backend:

```bash
cd backend
cp .env.example .env  # Windows: copy .env.example .env
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Terminal 2 - frontend:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open:
- http://localhost:3000 - sign-in and live reviewer/admin workspace
- http://localhost:3000/tickets - authenticated ticket intake, triage and history
- http://localhost:3000/demo - interactive fictional-data preview (no credentials or integrations required)
- http://localhost:8000/docs - backend API documentation

Set `BACKEND_API_URL=http://127.0.0.1:8000` in `.env.local` if the local backend runs elsewhere. The frontend uses a same-origin BFF and httpOnly session cookie; it does not store bearer tokens in localStorage/sessionStorage.

To sign in, bootstrap the first tenant administrator using the backend's `AUTH_BOOTSTRAP_TOKEN`, then log in through the frontend. Keep bootstrap and signing secrets private.

## Safety
- Demo mode uses hard-coded fictional sample tickets and never makes API calls.
- The live reviewer workspace can edit and approve/reject drafts; approval records a human decision only.
- No email, WhatsApp, CRM or other external provider is connected.
- Message delivery remains disabled. Approval must not be interpreted as a sent customer response.

## Validation

```bash
npm run lint
npm run build
npm run test:e2e
```

The current repository has prior CI evidence for the reviewer/admin frontend and BFF flows. Run the commands above against the latest commit before deployment.

## Latest CI validation

- Production build: [run 51561150439](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150439) passed.
- Browser E2E: [run 51562378762](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378762) passed 7/7, including authenticated ticket creation/triage/history, local demo priority/assignment, reviewer approval without sending, evidence rejection and BFF session/cross-origin checks.

## Interactive triage demo

The `/demo` route uses fictional browser-local tickets and does not require a backend session. Select a ticket, change its priority (Low/Normal/High/Urgent), assign it to a sample teammate, edit the draft, and approve or escalate it. These demo changes live only in React state and are not persisted or sent anywhere. The live API's tenant-safe assignment/priority endpoint is separate and is covered by backend tests.
