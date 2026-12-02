"""Synthetic demo data ONLY. No real people."""
from .models import *
from .security import hash_pw
def seed(s):
    Base.metadata.create_all(engine)
    if s.query(User).count(): return
    pa, pb = Provider(name="Oakfield Home Care (synthetic)"), Provider(name="Riverside Support (synthetic)")
    s.add_all([pa, pb]); s.flush()
    pw = hash_pw("Demo-Passw0rd!")
    s.add_all([User(email="sw1@demo.test", pw_hash=pw, role="social_worker", team="Duty Team"),
               User(email="sw2@demo.test", pw_hash=pw, role="social_worker", team="Duty Team"),
               User(email="mgr@demo.test", pw_hash=pw, role="service_manager", team="Duty Team"),
               User(email="audit@demo.test", pw_hash=pw, role="auditor"),
               User(email="oakfield@demo.test", pw_hash=pw, role="provider_worker", provider_id=pa.id),
               User(email="riverside@demo.test", pw_hash=pw, role="provider_worker", provider_id=pb.id)])
    r1 = Resident(ref="RES-0001", full_name="Margaret Ellison", dob="1941-03-14", internal_notes="Internal council note (synthetic)")
    r2 = Resident(ref="RES-0002", full_name="Tomasz Brandt", dob="1953-11-02", internal_notes="Internal council note (synthetic)")
    s.add_all([r1, r2]); s.flush()
    p1 = Placement(resident_id=r1.id, provider_id=pa.id, service="Domiciliary care")
    p2 = Placement(resident_id=r2.id, provider_id=pb.id, service="Day support")
    s.add_all([p1, p2]); s.flush()
    s.add_all([Visit(placement_id=p1.id, scheduled_for="2026-12-02T08:00"), Visit(placement_id=p2.id, scheduled_for="2026-12-02T10:00")])
    s.commit()
