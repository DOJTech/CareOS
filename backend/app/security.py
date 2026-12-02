import os, hashlib, hmac, secrets, datetime as dt, jwt
SECRET = os.getenv("CAREOS_SECRET") or secrets.token_hex(32)  # demo fallback: random per process
SESSION_MIN = int(os.getenv("CAREOS_SESSION_MINUTES", "30"))

def hash_pw(pw: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000).hex()
def check_pw(pw: str, stored: str) -> bool:
    salt, _ = stored.split("$")
    return hmac.compare_digest(hash_pw(pw, bytes.fromhex(salt)), stored)
def make_token(uid: int) -> str:
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=SESSION_MIN)
    return jwt.encode({"sub": str(uid), "exp": exp}, SECRET, "HS256")
def read_token(t: str) -> int:
    return int(jwt.decode(t, SECRET, algorithms=["HS256"])["sub"])

# Least-privilege: permissions are explicit per role, deny by default.
PERMS = {
    "system_admin": {"user:manage"},
    "service_manager": {"resident:read", "referral:approve", "alert:read", "alert:decide", "visit:report", "audit:none"},
    "social_worker": {"resident:read", "referral:write", "referral:triage", "alert:read", "alert:decide"},
    "auditor": {"audit:read"},
    "provider_worker": {"placement:read_own", "visit:report_own"},
}
