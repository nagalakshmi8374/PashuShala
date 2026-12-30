import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from app.extensions import db
from app.models import Advertisement, Category, Commission, Inventory, Listing, Settlement
from app.providers.base import compute_hmac_sha256
from tests.conftest import login_as


def _create_approved_listing(client, app, seller_hdrs, admin_hdrs, title="Gir Cow Test", price=50000, slug="cows"):
    cats = client.get("/api/v1/categories").get_json()["data"]
    cat_id = next(c["id"] for c in cats if c["slug"] == slug)
    res = client.post(
        "/api/v1/seller/listings",
        headers=seller_hdrs,
        json={
            "category_id": cat_id,
            "title": title,
            "breed": "Gir",
            "gender": "female",
            "age_label": "3 years",
            "description": "Healthy demonstration Gir dairy cow for automated acceptance testing.",
            "price": price,
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "city": "Tenali",
            "negotiation_enabled": True,
            "seller_declaration_accepted": True,
            "commission_terms_accepted": True,
            "submit_now": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    listing = res.get_json()["data"]
    assert listing["status"] == "submitted"
    assert listing["commission_preview"]["commission_amount"] == "0.00"

    # Verify not publicly visible to an anonymous visitor before admin approval
    anon = app.test_client()
    pub_before = anon.get(f"/api/v1/listings/{listing['id']}")
    assert pub_before.status_code == 404

    # Admin approves
    app_res = client.post(f"/api/v1/admin/listings/{listing['id']}/approve", headers=admin_hdrs, json={"reason": "OK"})
    assert app_res.status_code == 200
    assert app_res.get_json()["data"]["status"] == "active"

    # Now publicly visible to anonymous visitor
    pub_after = anon.get(f"/api/v1/listings/{listing['id']}")
    assert pub_after.status_code == 200
    return listing["id"]


def test_complete_50k_gir_cow_acceptance_scenario(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    # 1. Seller lists Gir cow ₹50,000 -> Admin approves
    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Gir Cow Acceptance ₹50K", 50000)

    # 2. Buyer submits purchase request
    pr_res = client.post(
        "/api/v1/buyer/purchase-requests",
        headers=buyer["headers"],
        json={"listing_id": listing_id, "proposed_price": 50000, "fulfillment_type": "collection", "message": "Interested!"},
    )
    assert pr_res.status_code == 201
    pr_id = pr_res.get_json()["data"]["id"]

    # 3. Seller accepts -> Order created & inventory reserved
    acc_res = client.post(f"/api/v1/seller/purchase-requests/{pr_id}/accept", headers=seller["headers"])
    assert acc_res.status_code == 200
    order = acc_res.get_json()["data"]["order"]
    assert order["eligible_amount"] == "50000.00"
    assert order["commission_amount"] == "0.00"
    assert order["seller_allocation"] == "50000.00"
    order_id = order["id"]

    # 4. Double booking prevention: another user cannot buy same reserved cow
    dual = login_as(client, "dual@farmconnect.demo")
    dup_req = client.post(
        "/api/v1/buyer/purchase-requests",
        headers=dual["headers"],
        json={"listing_id": listing_id, "proposed_price": 50000},
    )
    assert dup_req.status_code == 409

    # 5. Buyer initiates & verifies mock payment
    pay_init = client.post("/api/v1/payments/create-order", headers=buyer["headers"], json={"order_id": order_id})
    assert pay_init.status_code == 201
    payment_id = pay_init.get_json()["data"]["payment"]["id"]

    pay_ver = client.post("/api/v1/payments/verify", headers=buyer["headers"], json={"payment_id": payment_id, "outcome": "success"})
    assert pay_ver.status_code == 200
    pdata = pay_ver.get_json()["data"]
    assert pdata["payment"]["status"] == "successful"
    assert pdata["commission"]["gross_commission"] == "0.00"
    assert pdata["commission"]["seller_allocation"] == "50000.00"
    assert pdata["settlement"]["net_payable"] == "50000.00"

    # 6. Seller confirms handover -> Buyer confirms receipt
    f_res = client.post(f"/api/v1/seller/orders/{order_id}/fulfill", headers=seller["headers"], json={"status": "confirm_handover"})
    assert f_res.status_code == 200
    assert f_res.get_json()["data"]["status"] == "fulfilled"

    c_res = client.post(f"/api/v1/orders/{order_id}/confirm-receipt", headers=buyer["headers"])
    assert c_res.status_code == 200
    assert c_res.get_json()["data"]["status"] == "completed"

    # 7. Buyer leaves review & duplicate review is blocked
    rev_res = client.post("/api/v1/reviews", headers=buyer["headers"], json={"order_id": order_id, "rating": 5, "comment": "Excellent Gir cow and smooth handover!"})
    assert rev_res.status_code == 201
    dup_rev = client.post("/api/v1/reviews", headers=buyer["headers"], json={"order_id": order_id, "rating": 4, "comment": "Duplicate review attempt"})
    assert dup_rev.status_code == 409

    # 8. Admin dashboard reflects zero commission and ₹100k GTV (₹50k seed + ₹50k new)
    dash = client.get("/api/v1/admin/dashboard", headers=admin["headers"]).get_json()["data"]
    assert Decimal(dash["metrics"]["gross_commission"]) == Decimal("0.00")
    assert Decimal(dash["metrics"]["gross_transaction_value"]) == Decimal("100000.00")


def test_negotiated_price_scenario_60k_55k_57k(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Negotiation Cow", 60000)

    pr_res = client.post("/api/v1/buyer/purchase-requests", headers=buyer["headers"], json={"listing_id": listing_id, "proposed_price": 55000})
    assert pr_res.status_code == 201
    pr_id = pr_res.get_json()["data"]["id"]

    co_res = client.post(f"/api/v1/seller/purchase-requests/{pr_id}/counter-offer", headers=seller["headers"], json={"unit_price": 57000, "message": "Best final price"})
    assert co_res.status_code == 200
    assert co_res.get_json()["data"]["status"] == "counter_offered"

    acc_res = client.post(f"/api/v1/buyer/purchase-requests/{pr_id}/accept-counter", headers=buyer["headers"])
    assert acc_res.status_code == 200
    order = acc_res.get_json()["data"]["order"]
    assert order["eligible_amount"] == "57000.00"
    assert order["commission_amount"] == "0.00"
    assert order["seller_allocation"] == "57000.00"


def test_payment_failure_no_commission_and_retry(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Fail Pay Cow", 40000)
    ord_res = client.post("/api/v1/orders", headers=buyer["headers"], json={"listing_id": listing_id})
    order_id = ord_res.get_json()["data"]["id"]

    pay1 = client.post("/api/v1/payments/create-order", headers=buyer["headers"], json={"order_id": order_id}).get_json()["data"]["payment"]
    ver1 = client.post("/api/v1/payments/verify", headers=buyer["headers"], json={"payment_id": pay1["id"], "outcome": "failure"}).get_json()["data"]
    assert ver1["payment"]["status"] == "failed"
    assert ver1["order"]["status"] == "payment_failed"

    with app.app_context():
        assert Commission.query.filter_by(order_id=order_id).first() is None
        assert Settlement.query.filter_by(order_id=order_id).first() is None

    # Cancellation of unpaid failed order applies ZERO fee and releases inventory
    cxl_prev = client.get(f"/api/v1/orders/{order_id}/cancellation-preview", headers=buyer["headers"]).get_json()["data"]
    assert cxl_prev["fee_applies"] is False
    assert cxl_prev["applicable_fee"] == "0.00"

    cxl = client.post(f"/api/v1/orders/{order_id}/cancel", headers=buyer["headers"], json={"reason": "payment_failure"})
    assert cxl.status_code == 200
    assert client.get(f"/api/v1/listings/{listing_id}").get_json()["data"]["status"] == "active"


def test_duplicate_webhook_idempotency(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Webhook Cow", 30000)
    ord_id = client.post("/api/v1/orders", headers=buyer["headers"], json={"listing_id": listing_id}).get_json()["data"]["id"]
    pay = client.post("/api/v1/payments/create-order", headers=buyer["headers"], json={"order_id": ord_id}).get_json()["data"]["payment"]

    body = json.dumps({
        "event_id": "EVT_IDEM_TEST_001",
        "event_type": "payment.succeeded",
        "provider_order_id": pay["provider_order_id"],
        "provider_payment_id": "MOCKPAY_WH_001",
        "amount": "30000.00",
    }).encode("utf-8")
    sig = compute_hmac_sha256(body, app.config["PAYMENT_WEBHOOK_SECRET"])

    # Invalid signature must be rejected
    bad = client.post("/api/v1/payments/webhook", data=body, headers={"Content-Type": "application/json", "X-FarmConnect-Signature": "bad"})
    assert bad.status_code == 401

    # Valid webhook #1
    r1 = client.post("/api/v1/payments/webhook", data=body, headers={"Content-Type": "application/json", "X-FarmConnect-Signature": sig})
    assert r1.status_code == 200
    assert r1.get_json()["data"]["duplicate"] is False

    # Identical webhook #2 ignored idempotently
    r2 = client.post("/api/v1/payments/webhook", data=body, headers={"Content-Type": "application/json", "X-FarmConnect-Signature": sig})
    assert r2.status_code == 200
    assert r2.get_json()["data"]["duplicate"] is True

    with app.app_context():
        assert Commission.query.filter_by(order_id=ord_id).count() == 1
        assert Settlement.query.filter_by(order_id=ord_id).count() == 1


def test_refund_reverses_commission_and_settlement(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Refund Cow", 50000)
    ord_id = client.post("/api/v1/orders", headers=buyer["headers"], json={"listing_id": listing_id}).get_json()["data"]["id"]
    pay_id = client.post("/api/v1/payments/create-order", headers=buyer["headers"], json={"order_id": ord_id}).get_json()["data"]["payment"]["id"]
    client.post("/api/v1/payments/verify", headers=buyer["headers"], json={"payment_id": pay_id, "outcome": "success"})

    ref_req = client.post(f"/api/v1/payments/{pay_id}/refund-request", headers=buyer["headers"], json={"reason": "Animal condition mismatch"})
    assert ref_req.status_code == 201
    ref_id = ref_req.get_json()["data"]["id"]

    # Buyer cannot approve own refund
    assert client.post(f"/api/v1/admin/refunds/{ref_id}/approve", headers=buyer["headers"]).status_code == 403

    # Admin approves full refund
    app_ref = client.post(f"/api/v1/admin/refunds/{ref_id}/approve", headers=admin["headers"], json={"admin_note": "Approved"})
    assert app_ref.status_code == 200
    rdata = app_ref.get_json()["data"]
    assert rdata["status"] == "completed"
    assert rdata["commission_reversal"] == "0.00"
    assert rdata["seller_adjustment"] == "50000.00"


def test_advertisement_approval_and_auto_expiry(client, app):
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Ad Featured Cow", 52000)
    pkgs = client.get("/api/v1/advertisement-packages").get_json()["data"]
    ad_res = client.post("/api/v1/seller/advertisements", headers=seller["headers"], json={"listing_id": listing_id, "package_id": pkgs[0]["id"]})
    assert ad_res.status_code == 201
    ad_id = ad_res.get_json()["data"]["id"]

    # Admin approves
    assert client.post(f"/api/v1/admin/advertisements/{ad_id}/approve", headers=admin["headers"]).status_code == 200
    active_ids = [a["id"] for a in client.get("/api/v1/advertisements/active").get_json()["data"]]
    assert ad_id in active_ids

    # Force end date into the past and run expiry check
    with app.app_context():
        ad = db.session.get(Advertisement, ad_id)
        ad.ends_at = datetime.now(timezone.utc) - timedelta(hours=1)
        db.session.commit()

    exp_res = client.post("/api/v1/admin/advertisements/expire-check", headers=admin["headers"])
    assert exp_res.status_code == 200
    assert exp_res.get_json()["data"]["expired_count"] >= 1
    active_after = [a["id"] for a in client.get("/api/v1/advertisements/active").get_json()["data"]]
    assert ad_id not in active_after


def test_fraud_report_and_listing_suspension(client, app):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    admin = login_as(client, "admin@farmconnect.demo")

    listing_id = _create_approved_listing(client, app, seller["headers"], admin["headers"], "Suspicious Listing", 25000)
    rep = client.post(f"/api/v1/listings/{listing_id}/report", headers=buyer["headers"], json={"reason_category": "fraud", "description": "Suspected duplicate photo used across multiple websites."})
    assert rep.status_code == 201

    sus = client.post(f"/api/v1/admin/listings/{listing_id}/suspend", headers=admin["headers"], json={"reason": "Confirmed fraud report"})
    assert sus.status_code == 200
    assert app.test_client().get(f"/api/v1/listings/{listing_id}").status_code == 404


def test_otp_flow_and_role_security(client):
    # Unregistered mobile MUST be rejected on both request-otp and verify-otp
    unreg_req = client.post("/api/v1/auth/request-otp", json={"mobile": "9988776655"})
    assert unreg_req.status_code == 404
    assert unreg_req.get_json()["error_code"] == "MOBILE_NOT_REGISTERED"

    # Register the mobile number first
    reg = client.post("/api/v1/auth/register", json={
        "full_name": "OTP Test Farmer",
        "mobile": "9988776655",
        "role": "buyer",
        "terms_accepted": True,
        "privacy_accepted": True,
    })
    assert reg.status_code == 201
    assert "dev_otp" not in reg.get_json()["data"]

    # Request OTP for registered mobile & verify (mock provider allowed in testing env only)
    otp_req = client.post("/api/v1/auth/request-otp", json={"mobile": "9988776655"})
    assert otp_req.status_code == 200
    dev_otp = otp_req.get_json()["data"]["dev_otp"]

    # Wrong OTP fails
    bad_ver = client.post("/api/v1/auth/verify-otp", json={"mobile": "9988776655", "otp": "000000"})
    assert bad_ver.status_code == 400

    # Valid OTP logs in
    good_ver = client.post("/api/v1/auth/verify-otp", json={"mobile": "9988776655", "otp": dev_otp})
    assert good_ver.status_code == 200
    user_hdrs = {"Authorization": f"Bearer {good_ver.get_json()['data']['token']}"}

    # Normal user CANNOT self-activate admin role
    escalate = client.post("/api/v1/auth/activate-role", headers=user_hdrs, json={"role": "admin"})
    assert escalate.status_code == 403

    # Normal user CAN activate seller role (dual-role)
    dual = client.post("/api/v1/auth/activate-role", headers=user_hdrs, json={"role": "seller", "farm_name": "My Farm"})
    assert dual.status_code == 200
    assert "seller" in dual.get_json()["data"]["user"]["roles"]

    # Normal user CANNOT access admin dashboard
    assert client.get("/api/v1/admin/dashboard", headers=user_hdrs).status_code == 403

    # Buyer cannot access another seller's private listing edit endpoint
    buyer = login_as(client, "buyer@farmconnect.demo")
    assert client.get("/api/v1/seller/listings", headers=buyer["headers"]).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=buyer["headers"]).status_code == 403


def test_messaging_privacy_and_complaints(client):
    buyer = login_as(client, "buyer@farmconnect.demo")
    seller = login_as(client, "seller@farmconnect.demo")
    other = login_as(client, "seller2@farmconnect.demo")

    conv = client.post(
        "/api/v1/conversations",
        headers=buyer["headers"],
        json={"recipient_id": seller["user"]["id"], "initial_message": "Is farm inspection available?"},
    )
    assert conv.status_code in (200, 201)
    conv_id = conv.get_json()["data"]["id"]

    # Unrelated user cannot read conversation
    assert client.get(f"/api/v1/conversations/{conv_id}/messages", headers=other["headers"]).status_code == 403

    # Seller can read & reply
    msgs = client.get(f"/api/v1/conversations/{conv_id}/messages", headers=seller["headers"])
    assert msgs.status_code == 200
    assert client.post(f"/api/v1/conversations/{conv_id}/messages", headers=seller["headers"], json={"body": "Yes, tomorrow morning!"}).status_code == 201

    # Complaint submission & admin resolution
    comp = client.post("/api/v1/complaints", headers=buyer["headers"], json={"category": "delivery", "subject": "Delivery delay query", "description": "Need confirmation on delivery vehicle timing."})
    assert comp.status_code == 201
    comp_id = comp.get_json()["data"]["id"]
    admin = login_as(client, "admin@farmconnect.demo")
    res = client.patch(f"/api/v1/admin/complaints/{comp_id}", headers=admin["headers"], json={"status": "resolved", "admin_response": "Confirmed for 8 AM."})
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "resolved"


def test_email_otp_login_flow(client):
    # Unregistered email MUST be rejected
    unreg = client.post("/api/v1/auth/request-email-otp", json={"email": "unknown@farmconnect.demo"})
    assert unreg.status_code == 404
    assert unreg.get_json()["error_code"] == "EMAIL_NOT_REGISTERED"

    # Request email OTP for registered seeded buyer
    req = client.post("/api/v1/auth/request-email-otp", json={"email": "buyer@farmconnect.demo"})
    assert req.status_code == 200
    data = req.get_json()["data"]
    assert data["email"] == "buyer@farmconnect.demo"
    code = data["dev_otp"]

    # Wrong code fails
    bad = client.post("/api/v1/auth/verify-email-otp", json={"email": "buyer@farmconnect.demo", "otp": "000000"})
    assert bad.status_code == 400

    # Valid code logs in and marks email verified
    good = client.post("/api/v1/auth/verify-email-otp", json={"email": "buyer@farmconnect.demo", "otp": code})
    assert good.status_code == 200
    body = good.get_json()["data"]
    assert body["token"]
    assert body["user"]["is_email_verified"] is True

    # Reusing the same code fails
    reuse = client.post("/api/v1/auth/verify-email-otp", json={"email": "buyer@farmconnect.demo", "otp": code})
    assert reuse.status_code == 400
