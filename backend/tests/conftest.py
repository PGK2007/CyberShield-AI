import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Isolated DB + rate limiting off for the test run. Must be set before app import.
_db = Path(__file__).resolve().parents[1] / "test_cybershield.db"
if _db.exists():
    _db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from app.core.database import Base, engine
    import app.models  # noqa: F401  (register tables)
    from app.main import app
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if _db.exists():
        _db.unlink()


@pytest.fixture(scope="session")
def user_token(client):
    r = client.post("/api/v1/auth/register", json={"email": "t@example.com", "password": "Passw0rd!", "full_name": "T"})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


@pytest.fixture(scope="session")
def auth(user_token):
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture(scope="session")
def admin_auth(client):
    from app.core.database import SessionLocal
    from app.core.security import hash_password
    from app.models.user import User
    with SessionLocal() as db:
        db.add(User(email="boss@example.com", hashed_password=hash_password("Admin@1234"), role="admin", full_name="Boss"))
        db.commit()
    r = client.post("/api/v1/auth/login", json={"email": "boss@example.com", "password": "Admin@1234"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
