"""SS-11 (corrective): access tokens expire and can be refreshed."""
from datetime import datetime, timedelta, timezone

from jose import jwt

from backend.app.security import ALGORITHM, SECRET_KEY
from conftest import register_login


def login(client):
    register_login(client, "Ali", "ali@test.pk", "customer")
    return client.post("/api/auth/login", json={"email": "ali@test.pk", "password": "password123"}).json()


def test_access_token_has_expiry(client):
    tok = login(client)
    claims = jwt.get_unverified_claims(tok["access_token"])
    assert claims["type"] == "access"
    life = claims["exp"] - datetime.now(timezone.utc).timestamp()
    assert 0 < life <= 30 * 60 + 5


def test_expired_token_rejected(client):
    tok = login(client)
    sub = jwt.get_unverified_claims(tok["access_token"])["sub"]
    old = jwt.encode({"sub": sub, "role": "customer", "type": "access",
                      "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, SECRET_KEY, algorithm=ALGORITHM)
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {old}"})
    assert r.status_code == 401 and r.json()["detail"] == "Session expired"


def test_v1_token_without_exp_rejected(client):
    tok = login(client)
    sub = jwt.get_unverified_claims(tok["access_token"])["sub"]
    v1_token = jwt.encode({"sub": sub, "role": "customer"}, SECRET_KEY, algorithm=ALGORITHM)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {v1_token}"}).status_code == 401


def test_refresh_flow_and_token_types(client):
    tok = login(client)
    # a refresh token cannot be used as an access token
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok['refresh_token']}"}).status_code == 401
    new = client.post("/api/auth/refresh", json={"refresh_token": tok["refresh_token"]})
    assert new.status_code == 200
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new.json()['access_token']}"}).status_code == 200
    # an access token cannot be used to refresh
    assert client.post("/api/auth/refresh", json={"refresh_token": tok["access_token"]}).status_code == 401
