# Shield PhishGuard

Phishing simulation and awareness-training platform for **authorised internal testing only**. Security teams build campaigns from fake email templates, send them to staff, track opens/clicks/submissions, enrol anyone who falls for one into a training module, and monitor per-user risk scores.

> **Legal notice.** Only run simulations against your own organisation with written authorisation from management. Using it on third parties without authorisation is illegal.

![Dashboard: campaign rates and per-user risk scores](docs/dashboard.png)

*The dashboard, populated with fictional demo employees.*

## Features
- **Campaign builder:** template + target group + optional training module; launch is a separate, confirmed step.
- **Email templates:** HTML with `{{FirstName}} {{LastName}} {{Email}} {{URL}} {{Tracker}}` placeholders; optional fake sign-in page.
- **Click tracking:** unique per-recipient link; open pixel; submission and "report" events.
- **Training modules:** auto-assigned on click/submit; employees complete them on a no-login page.
- **Risk scores (0-100):** open +5, click +25, submit +40, report −20, completed training −15, per user, summed across campaigns. Low < 25 ≤ medium < 60 ≤ high.
- **Dashboard** with rates, per-user scores, recent campaigns, and an **audit log**.

## Built-in safeguards
- `ALLOWED_TARGET_DOMAINS` allow-list, enforced at CSV import **and** at launch. Empty list = nothing can be sent.
- Launching needs an explicit "I have written authorisation" confirmation, recorded with the admin's name.
- **Passwords typed into the fake sign-in form are never read or stored**, only the fact a submission happened (covered by a test).
- Every admin action is written to the audit log; admin API requires a JWT login.
- Emails carry an `X-PhishGuard-Simulation: true` header so your mail gateway can identify them.

## Stack
FastAPI (Python) · SQLAlchemy · PostgreSQL · SMTP (`smtplib`) · React + Vite · Caddy · Docker Compose.

```
Browser ─► Caddy :8080 ─┬─► React admin UI
                        ├─► /api ─► FastAPI ─► PostgreSQL, SMTP
                        └─► /t/* , /learn/*  (employee tracking & training pages)
```

## Run it
```bash
cp .env.example .env      # then set SECRET_KEY, ADMIN_PASSWORD, DB_PASSWORD, ALLOWED_TARGET_DOMAINS
docker compose up --build
```
- Admin UI: http://localhost:8080 (log in with `ADMIN_USERNAME` / `ADMIN_PASSWORD`)
- Test inbox (Mailpit): http://localhost:8025. All simulated mail lands here until you point `SMTP_*` at a real server.

Quick start: Targets → import `sample-employees.csv` (set `ALLOWED_TARGET_DOMAINS=example.test`) → Campaigns → create → tick authorisation → Launch → open Mailpit and click the link.

## Develop / test
```bash
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest                                   # uses SQLite, no services needed
ALLOWED_TARGET_DOMAINS=example.test uvicorn app.main:app --reload   # :8000
cd ../frontend && npm install && npm run dev       # :5173, proxies to :8000
```
For production, serve over HTTPS, set a strong `SECRET_KEY` and `ADMIN_PASSWORD`, and use a real SMTP relay that your mail gateway allow-lists.
