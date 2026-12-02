# CAREOS - Claude Code kickoff (paste into Claude Code in your repo)

Context: CAREOS, Reflex Forge's social care operating system, demo for Wolverhampton City Council.
Master spec: CAREOS_MASTER_PROMPT.md (attached). Existing Stage 1 code is in /backend. Build in stages, one at a time.

Rules for every stage:
1. First inspect the repo and summarise what exists. Preserve working code; do not create a second app.
2. Show a short plan, then implement. Run tests. Fix failures before reporting.
3. Synthetic data only. No secrets in git. Do not claim compliance, certification or interoperability.
4. No AI decisions on eligibility, capacity, safeguarding, placement or funding. AI output is labelled, sourced, editable, approved by a human, audited.
5. No decorative buttons. Every control calls a real API and persists.
6. End each stage with: what works, what is tested, what is NOT done.

Stage 1 - Foundation: add Alembic migrations on Postgres; full schema from section 12; all 11 roles; MFA (TOTP) hook; account suspension; session handling; seed.
  Accept: migrations run clean; permission matrix tests per role; audit on every read/write.
Stage 2 - Core workflow: Resident 360, duplicate review queue (human merge), assessments (Care Act template), care plans, approvals with separation of duties.
  Accept: Scenarios 1-3 pass end to end via API and browser; direct-API approval bypass tests.
Stage 3 - Safeguard + Continuity Engine: concern workflow, urgent-action panel, evidence, escalation deadlines; engine for missed visits, overdue reviews/assessments, unconfirmed placements, expiring documents; alert kinds: confirmed_event / overdue_task / missing_info / predicted_risk.
  Accept: Scenarios 4-5; no alert without a stored source record.
Stage 4 - ProviderLink + portal: provider profiles, placement requests/confirmations, document expiry, incidents, role-restricted portal.
  Accept: Scenario 7; sensitive data absent from search, notifications, reports.
Stage 5 - Workforce, Finance, Council Intelligence: caseloads, budgets, variance alerts, dashboards computed from DB with period + data freshness shown.
  Accept: Scenario 6; no hardcoded chart values.
Stage 6 - Resident portal, Care Journey Graph, AI drafts (adapter + clearly labelled synthetic mode).
Stage 7 - Hardening and docs: React/TS/Vite/Tailwind frontend wired to API, Playwright e2e, axe accessibility checks, concurrency tests, Scenario 8, then README, SYSTEM_ARCHITECTURE, DATABASE_SCHEMA, API_DOCUMENTATION, SECURITY_MODEL, DPIA_PREPARATION, TESTING_REPORT, DEPLOYMENT_GUIDE, MVP_SCOPE, KNOWN_LIMITATIONS.

Start with Stage 1 now.
