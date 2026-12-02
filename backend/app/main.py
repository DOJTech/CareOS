from fastapi import FastAPI, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
import jwt
from .models import *
from .security import *

app = FastAPI(title="CAREOS API (synthetic demo)", version="0.1.0")

def db():
    s = SessionLocal()
    try: yield s
    finally: s.close()

def audit(s, user, action, otype, oid, detail=""):
    s.add(AuditEvent(user_id=user.id if user else None, action=action, object_type=otype, object_id=str(oid), detail=detail))

def current_user(authorization: str = Header(default=""), s: Session = Depends(db)) -> User:
    try: uid = read_token(authorization.removeprefix("Bearer "))
    except jwt.PyJWTError: raise HTTPException(401, "Session invalid or expired")
    u = s.get(User, uid)
    if not u or u.suspended: raise HTTPException(401, "Account unavailable")
    return u

def need(user: User, perm: str):
    if perm not in PERMS.get(user.role, set()):
        raise HTTPException(403, f"Role '{user.role}' lacks permission '{perm}'")

class Login(BaseModel): email: str; password: str
@app.post("/auth/login")
def login(b: Login, s: Session = Depends(db)):
    u = s.scalar(select(User).where(User.email == b.email))
    if not u or u.suspended or not check_pw(b.password, u.pw_hash):
        audit(s, None, "login_failed", "user", b.email); s.commit()
        raise HTTPException(401, "Invalid credentials")
    audit(s, u, "login", "user", u.id); s.commit()
    return {"token": make_token(u.id), "role": u.role, "expires_minutes": SESSION_MIN}

@app.get("/residents/{rid}")
def get_resident(rid: int, u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "resident:read")
    r = s.get(Resident, rid)
    if not r: raise HTTPException(404, "Not found")
    audit(s, u, "view", "resident", rid); s.commit()   # every access is recorded
    return {"id": r.id, "ref": r.ref, "full_name": r.full_name, "dob": r.dob, "internal_notes": r.internal_notes}

class ReferralIn(BaseModel):
    source: str = Field(min_length=2); full_name: str = Field(min_length=2)
    dob: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$"); urgency: str = Field(default="routine", pattern="^(routine|urgent)$")

@app.post("/referrals", status_code=201)
def create_referral(b: ReferralIn, u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "referral:write")
    # Possible-duplicate check: FLAGS for human review. Never merges automatically.
    dup = s.scalar(select(Resident).where(Resident.full_name.ilike(b.full_name), Resident.dob == b.dob))
    n = len(s.scalars(select(Referral)).all()) + 1
    r = Referral(ref=f"REF-{n:05d}", source=b.source, full_name=b.full_name, dob=b.dob, urgency=b.urgency,
                 possible_duplicate_of=dup.id if dup else None)
    s.add(r); s.flush(); audit(s, u, "create", "referral", r.id, f"urgency={b.urgency}"); s.commit()
    return {"id": r.id, "ref": r.ref, "status": r.status, "possible_duplicate_of": r.possible_duplicate_of,
            "next_action": "Triage required" + (" - duplicate review needed" if dup else "")}

@app.post("/referrals/{rid}/triage")
def triage(rid: int, u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "referral:triage")
    r = s.get(Referral, rid) or (_ for _ in ()).throw(HTTPException(404, "Not found"))
    r.triaged_by, r.status = u.id, "triaged"; audit(s, u, "triage", "referral", rid); s.commit()
    return {"status": r.status}

@app.post("/referrals/{rid}/approve")
def approve(rid: int, u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "referral:approve")
    r = s.get(Referral, rid) or (_ for _ in ()).throw(HTTPException(404, "Not found"))
    if r.status != "triaged": raise HTTPException(409, "Referral must be triaged first")
    if r.triaged_by == u.id: raise HTTPException(403, "Separation of duties: you cannot approve your own triage")
    r.approved_by, r.status = u.id, "approved"; audit(s, u, "approve", "referral", rid); s.commit()
    return {"status": r.status}

@app.get("/provider/placements")
def my_placements(u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "placement:read_own")
    rows = s.scalars(select(Placement).where(Placement.provider_id == u.provider_id)).all()
    audit(s, u, "list", "placement", "own"); s.commit()
    # Minimal data only: no names, no internal notes, no unrelated residents.
    return [{"placement_id": p.id, "service": p.service, "status": p.status} for p in rows]

@app.post("/visits/{vid}/missed", status_code=201)
def report_missed(vid: int, u: User = Depends(current_user), s: Session = Depends(db)):
    v = s.get(Visit, vid) or (_ for _ in ()).throw(HTTPException(404, "Not found"))
    p = s.get(Placement, v.placement_id)
    if "visit:report" in PERMS[u.role]: pass
    elif "visit:report_own" in PERMS[u.role] and u.provider_id == p.provider_id: pass
    else: raise HTTPException(403, "Not permitted to report on this visit")
    if v.status == "missed": raise HTTPException(409, "Already recorded as missed")  # duplicate submission guard
    v.status = "missed"
    a = Alert(kind="confirmed_event", trigger=f"Visit {vid} scheduled {v.scheduled_for} recorded as missed",
              why_it_matters="A scheduled care visit did not take place; the person may have unmet needs.",
              evidence_source=f"visit:{vid} reported by user:{u.id}", responsible_team="Adult Social Care - Duty Team",
              recommendation="Contact provider and resident today to confirm welfare and rearrange the visit.",
              placement_id=p.id)
    s.add(a); s.flush(); audit(s, u, "missed_visit", "visit", vid, f"alert={a.id}"); s.commit()
    return {"alert_id": a.id, "kind": a.kind}

class Decision(BaseModel): decision: str = Field(pattern="^(accept|modify|reject)$"); note: str = Field(min_length=3)
@app.post("/alerts/{aid}/decide")
def decide(aid: int, b: Decision, u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "alert:decide")
    a = s.get(Alert, aid) or (_ for _ in ()).throw(HTTPException(404, "Not found"))
    if a.decision: raise HTTPException(409, "Decision already recorded")
    a.decision, a.decision_note, a.decided_by, a.status = b.decision, b.note, u.id, "in_progress" if b.decision != "reject" else "closed"
    audit(s, u, f"alert_{b.decision}", "alert", aid, b.note); s.commit()
    return {"status": a.status}

@app.get("/alerts")
def alerts(u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "alert:read")
    return [{"id": a.id, "kind": a.kind, "trigger": a.trigger, "evidence_source": a.evidence_source,
             "team": a.responsible_team, "recommendation": a.recommendation, "status": a.status}
            for a in s.scalars(select(Alert)).all()]

@app.get("/audit")
def audit_log(u: User = Depends(current_user), s: Session = Depends(db)):
    need(u, "audit:read")
    audit(s, u, "view", "audit_log", "all"); s.commit()
    return [{"at": e.at.isoformat(), "user_id": e.user_id, "action": e.action, "object": f"{e.object_type}:{e.object_id}", "detail": e.detail}
            for e in s.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(200))]
