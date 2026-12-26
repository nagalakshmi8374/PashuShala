import pytest
from config import ProductionConfig
from app.utils.csv_export import csv_response
from tests.conftest import login_as


def test_production_config_fails_safely_without_live_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError) as exc:
        ProductionConfig.validate()
    msg = str(exc.value)
    assert "SECRET_KEY" in msg
    assert "mock" in msg.lower()


def test_csv_formula_injection_neutralized(app):
    with app.app_context():
        resp = csv_response("test.csv", ["Name", "Formula"], [["Safe", "=CMD|' /C calc'!A0"]])
        body = resp.get_data(as_text=True)
        assert "'=CMD" in body


def test_unauthenticated_protected_endpoints_rejected(client):
    assert client.get("/api/v1/buyer/dashboard").status_code == 401
    assert client.get("/api/v1/seller/dashboard").status_code == 401
    assert client.get("/api/v1/admin/dashboard").status_code == 401
    assert client.get("/api/v1/conversations").status_code == 401


def test_cross_seller_idor_prevented(client):
    s1 = login_as(client, "seller@farmconnect.demo")
    s2 = login_as(client, "seller2@farmconnect.demo")
    s1_listings = client.get("/api/v1/seller/listings", headers=s1["headers"]).get_json()["data"]
    assert len(s1_listings) > 0
    s1_lid = s1_listings[0]["id"]

    # Seller 2 cannot view private details, update, or delete Seller 1's listing
    assert client.get(f"/api/v1/seller/listings/{s1_lid}", headers=s2["headers"]).status_code == 403
    assert client.patch(f"/api/v1/seller/listings/{s1_lid}", headers=s2["headers"], json={"price": 1}).status_code == 403
    assert client.delete(f"/api/v1/seller/listings/{s1_lid}", headers=s2["headers"]).status_code == 404


def test_security_headers_present(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
