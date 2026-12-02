from .main import app
from .models import SessionLocal
from .seed import seed
with SessionLocal() as s: seed(s)
