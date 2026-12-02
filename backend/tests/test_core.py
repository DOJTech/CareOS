import os, pytest
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
if os.path.exists("test.db"): os.remove("test.db")
from fastapi.testclient import TestClient
from app.startup import app
c = TestClient(app)
def tok(e):
    r = c.post("/auth/login", json={"email": e, "password": "Demo-Passw0rd!"}); assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}

def test_bad_login_and_no_token():
    assert c.post("/auth/login", json={"email": "sw1@demo.test", "password": "x"}).status_code == 401
    assert c.get("/residents/1").status_code == 401
def test_provider_cannot_read_residents_or_see_others():
    h = tok("oakfield@demo.test")
    assert c.get("/residents/1", headers=h).status_code == 403
    rows = c.get("/provider/placements", headers=h).json()
    assert len(rows) == 1 and "full_name" not in rows[0] and "internal_notes" not in str(rows)
def test_provider_cannot_report_other_providers_visit():
    assert c.post("/visits/2/missed", headers=tok("oakfield@demo.test")).status_code == 403
def test_duplicate_flagged_not_merged_and_validation():
    h = tok("sw1@demo.test")
    r = c.post("/referrals", headers=h, json={"source": "GP", "full_name": "margaret ellison", "dob": "1941-03-14"})
    assert r.status_code == 201 and r.json()["possible_duplicate_of"] == 1
    assert c.post("/referrals", headers=h, json={"source": "GP", "full_name": "A", "dob": "bad"}).status_code == 422
def test_separation_of_duties_and_direct_api_bypass():
    sw1, sw2, mgr = tok("sw1@demo.test"), tok("sw2@demo.test"), tok("mgr@demo.test")
    rid = c.post("/referrals", headers=sw1, json={"source": "Hospital", "full_name": "Test Person", "dob": "1950-01-01"}).json()["id"]
    assert c.post(f"/referrals/{rid}/approve", headers=mgr).status_code == 409   # not triaged yet
    assert c.post(f"/referrals/{rid}/triage", headers=sw1).status_code == 200
    assert c.post(f"/referrals/{rid}/approve", headers=sw1).status_code == 403   # no permission + not independent
    assert c.post(f"/referrals/{rid}/approve", headers=mgr).status_code == 200
def test_missed_visit_creates_alert_and_blocks_duplicate_and_decision_recorded():
    assert c.post("/visits/1/missed", headers=tok("oakfield@demo.test")).status_code == 201
    assert c.post("/visits/1/missed", headers=tok("oakfield@demo.test")).status_code == 409
    mgr = tok("mgr@demo.test")
    a = c.get("/alerts", headers=mgr).json()[0]
    assert a["kind"] == "confirmed_event" and a["evidence_source"].startswith("visit:1")
    assert c.post(f"/alerts/{a['id']}/decide", headers=mgr, json={"decision": "accept", "note": "Duty team to call"}).status_code == 200
    assert c.post(f"/alerts/{a['id']}/decide", headers=mgr, json={"decision": "reject", "note": "again"}).status_code == 409
def test_audit_access_and_content():
    tok("sw1@demo.test"); c.get("/residents/1", headers=tok("sw1@demo.test"))
    assert c.get("/audit", headers=tok("sw1@demo.test")).status_code == 403
    log = c.get("/audit", headers=tok("audit@demo.test")).json()
    acts = {e["action"] for e in log}
    assert {"view", "login", "login_failed", "missed_visit", "approve"} <= acts
