# CAREOS - Stage 1 backend (synthetic demo)
Reflex Forge. Synthetic data only. Not certified or approved for any regulatory standard.

Run: `cd backend && pip install -r requirements.txt && uvicorn app.startup:app --reload` then open /docs.
Test: `python -m pytest -q` (7 passing: auth, provider scoping, duplicate flagging, separation of duties, missed-visit alert, audit).
Demo logins (password `Demo-Passw0rd!`): sw1@, sw2@, mgr@, audit@, oakfield@, riverside@ + `demo.test`.
Set CAREOS_SECRET and DATABASE_URL (Postgres) via env; see .env.example.

Done in Stage 1: login + expiry, deny-by-default role permissions, audit on reads/writes, referral registration with
duplicate FLAGGING (never auto-merge), triage -> independent approval, provider-scoped placements, missed visit ->
confirmed-event continuity alert with evidence + accept/modify/reject decision.
Not yet: migrations (Alembic), MFA, remaining roles/modules, rate limiting, document storage, concurrency tests.
