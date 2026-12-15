"""Acceptance tests for the ten Version 1.0 stories (SS-1 to SS-10)."""
from conftest import register_login

MEAS = {"chest": 36, "waist": 30, "length": 42}


# SS-1 Register
def test_ss1_register_and_duplicate_email(client):
    r = client.post("/api/auth/register", json={"name": "Ali", "email": "ali@test.pk", "password": "password123", "role": "customer"})
    assert r.status_code == 201
    r = client.post("/api/auth/register", json={"name": "Ali", "email": "ali@test.pk", "password": "password123", "role": "customer"})
    assert r.status_code == 409 and r.json()["detail"] == "Email already in use"


def test_ss1_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"name": "Ali", "email": "a@test.pk", "password": "short", "role": "customer"})
    assert r.status_code == 422


# SS-2 Log in and log out
def test_ss2_login_success_and_failure(client):
    register_login(client, "Ali", "ali@test.pk", "customer")
    r = client.post("/api/auth/login", json={"email": "ali@test.pk", "password": "wrongpass1"})
    assert r.status_code == 401 and r.json()["detail"] == "Invalid email or password"
    tok = client.post("/api/auth/login", json={"email": "ali@test.pk", "password": "password123"}).json()
    assert tok["role"] == "customer"
    h = {"Authorization": f"Bearer {tok['access_token']}"}
    assert client.get("/api/auth/me", headers=h).status_code == 200
    assert client.post("/api/auth/logout", headers=h).status_code == 200


# SS-3 Browse and filter tailors
def test_ss3_browse_and_filter(setup):
    client, *_ = setup
    assert len(client.get("/api/tailors").json()) == 1
    assert client.get("/api/tailors?q=bridal").json()[0]["starting_price"] == 2500
    assert client.get("/api/tailors?city=Karachi").json() == []
    assert client.get("/api/tailors?max_price=1000").json() == []


# SS-4 Tailor profile and portfolio
def test_ss4_profile(setup):
    client, th, _, tid = setup
    client.post("/api/tailors/me/portfolio?title=Bridal&image_url=/uploads/x.png", headers=th)
    p = client.get(f"/api/tailors/{tid}").json()
    assert p["experience_years"] == 8 and len(p["prices"]) == 2 and len(p["portfolio"]) == 1


# SS-5 Upload a design image
def test_ss5_upload_rules(setup):
    client, _, ch, _ = setup
    ok = client.post("/api/designs", headers=ch, files={"file": ("d.png", b"\x89PNG fake", "image/png")})
    assert ok.status_code == 201 and ok.json()["url"].startswith("/uploads/")
    bad = client.post("/api/designs", headers=ch, files={"file": ("d.gif", b"GIF", "image/gif")})
    assert bad.status_code == 400
    big = client.post("/api/designs", headers=ch, files={"file": ("d.jpg", b"0" * (5 * 1024 * 1024 + 1), "image/jpeg")})
    assert big.status_code == 400


# SS-6 Place an order
def test_ss6_place_order(setup):
    client, _, ch, tid = setup
    r = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": MEAS})
    assert r.status_code == 201 and r.json()["status"] == "Pending" and r.json()["price"] == 6000
    bad = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": {"chest": -1}})
    assert bad.status_code == 400


# SS-7 Accept / reject and update status
def test_ss7_status_flow(setup):
    client, th, ch, tid = setup
    oid = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": MEAS}).json()["id"]
    assert client.post(f"/api/orders/{oid}/status", headers=th, json={"action": "Ready"}).status_code == 400
    assert client.post(f"/api/orders/{oid}/status", headers=th, json={"action": "accept"}).json()["status"] == "Accepted"
    for s in ["Cutting", "Stitching", "Ready", "Delivered"]:
        assert client.post(f"/api/orders/{oid}/status", headers=th, json={"action": s}).json()["status"] == s
    oid2 = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": MEAS}).json()["id"]
    r = client.post(f"/api/orders/{oid2}/status", headers=th, json={"action": "reject", "reason": "Too busy"})
    assert r.json()["status"] == "Rejected" and r.json()["reject_reason"] == "Too busy"


# SS-8 Track order status
def test_ss8_timeline(setup):
    client, th, ch, tid = setup
    oid = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": MEAS}).json()["id"]
    client.post(f"/api/orders/{oid}/status", headers=th, json={"action": "accept"})
    o = client.get(f"/api/orders/{oid}", headers=ch).json()
    assert [h["status"] for h in o["timeline"]] == ["Pending", "Accepted"]
    assert client.get("/api/orders/mine", headers=ch).json()[0]["status"] == "Accepted"


# SS-9 Chat
def test_ss9_chat(setup):
    client, th, ch, tid = setup
    tailor_user = client.get(f"/api/tailors/{tid}").json()["user_id"]
    assert client.post("/api/chat", headers=ch, json={"receiver_id": tailor_user, "text": "Salam, is bridal available?"}).status_code == 201
    customer_id = client.get("/api/auth/me", headers=ch).json()["id"]
    msgs = client.get(f"/api/chat/{customer_id}", headers=th).json()
    assert msgs[0]["text"].startswith("Salam") and msgs[0]["mine"] is False


# SS-10 Rate and review
def test_ss10_review_only_after_delivery(setup):
    client, th, ch, tid = setup
    oid = client.post("/api/orders", headers=ch, json={"tailor_id": tid, "garment_type": "Formal dress", "measurements": MEAS}).json()["id"]
    assert client.post("/api/reviews", headers=ch, json={"order_id": oid, "rating": 5}).status_code == 400
    for s in ["accept", "Cutting", "Stitching", "Ready", "Delivered"]:
        client.post(f"/api/orders/{oid}/status", headers=th, json={"action": s})
    r = client.post("/api/reviews", headers=ch, json={"order_id": oid, "rating": 4, "comment": "Good"})
    assert r.status_code == 201 and r.json()["tailor_rating"] == 4.0
    assert client.get(f"/api/tailors/{tid}").json()["review_count"] == 1
