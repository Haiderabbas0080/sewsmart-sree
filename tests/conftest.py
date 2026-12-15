import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["SEWSMART_DB"] = f"sqlite:///{_db.name}"

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.database import Base, engine  # noqa: E402
from backend.app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestClient(app)


def register_login(client, name, email, role, password="password123"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password, "role": role})
    assert r.status_code == 201, r.text
    tok = client.post("/api/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture()
def setup(client):
    """A tailor with prices and a customer, both logged in."""
    th = register_login(client, "Ayesha Khan", "ayesha@test.pk", "tailor")
    client.put("/api/tailors/me/profile", headers=th, json={
        "city": "Lahore", "experience_years": 8, "categories": ["bridal", "formal"], "bio": "Bridal wear",
        "prices": {"Formal dress": 6000, "Shalwar kameez": 2500}})
    ch = register_login(client, "Haider Abbas", "haider@test.pk", "customer")
    tailor_id = client.get("/api/tailors").json()[0]["id"]
    return client, th, ch, tailor_id
