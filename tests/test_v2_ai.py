"""SS-12 (perfective): AI tailor recommendations."""
from unittest.mock import patch

from backend.app.ai.recommender import CustomerProfile, TailorDoc, budget_fit, recommend
from conftest import register_login

DOCS = [
    TailorDoc(1, "Ayesha", "bridal lehenga formal embroidery lahore", 4.5, {"Bridal lehenga": 25000, "Formal dress": 6000}),
    TailorDoc(2, "Fatima", "shalwar kameez kurta casual lahore", 4.0, {"Shalwar kameez": 1800, "Kurta": 1200}),
    TailorDoc(3, "Hina", "bridal sharara embroidery karachi", 5.0, {"Sharara": 15000, "Bridal lehenga": 30000}),
]


def test_text_match_ranks_relevant_tailors_first():
    top = recommend(DOCS, CustomerProfile(keywords="bridal lehenga embroidery"))
    assert {top[0]["tailor_id"], top[1]["tailor_id"]} == {1, 3}
    assert top[-1]["tailor_id"] == 2


def test_budget_changes_ranking():
    cheap = recommend(DOCS, CustomerProfile(keywords="bridal lehenga", garment="Bridal lehenga", budget=25000))
    assert cheap[0]["tailor_id"] == 1 and "budget" in cheap[0]["reason"]


def test_past_orders_used_when_no_keywords():
    top = recommend(DOCS, CustomerProfile(past_garments=["Kurta"], past_tailor_ids=[2]))
    assert top[0]["tailor_id"] == 2 and "ordered here before" in top[0]["reason"]


def test_budget_fit_bounds():
    assert budget_fit({"Kurta": 1000}, "Kurta", 2000) == 1.0
    assert budget_fit({"Kurta": 4000}, "Kurta", 2000) == 0.0
    assert budget_fit({}, None, None) == 0.5


def test_endpoint_returns_top5_with_reason(setup):
    client, _, ch, tid = setup
    r = client.get("/api/tailors/recommended?q=bridal&budget=7000", headers=ch)
    assert r.status_code == 200
    rec = r.json()[0]
    assert rec["id"] == tid and 0 <= rec["match"] <= 100 and rec["reason"]


def test_endpoint_only_for_customers(setup):
    client, th, _, _ = setup
    assert client.get("/api/tailors/recommended", headers=th).status_code == 403


def test_fallback_when_ai_fails(setup):
    client, _, ch, _ = setup
    with patch("backend.app.routers.tailors.recommend", side_effect=RuntimeError("model down")):
        r = client.get("/api/tailors/recommended?q=bridal", headers=ch)
    assert r.status_code == 200 and r.json() == []
    assert len(client.get("/api/tailors").json()) == 1  # normal browsing (SS-3) still works
