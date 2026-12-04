"""Automated tests for Client Payment Proof upload, Finance approval, and Trial Balance."""
import io


def test_payment_proof_rejects_invalid_signature(client, auth_headers_client_a, sample_invoice_a):
    fake_png = io.BytesIO(b"not-a-real-png-binary")
    res = client.post(
        f"/api/v1/finance/portal/my-invoices/{sample_invoice_a.id}/payment-proof",
        data={"amount": "1000", "utr": "UTR-FAKE-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("fake.png", fake_png, "image/png")},
        headers=auth_headers_client_a,
    )
    assert res.status_code == 422


def test_payment_proof_client_b_isolation(client, auth_headers_client_b, sample_invoice_a):
    valid_pdf = io.BytesIO(b"%PDF-1.4\n%test\n")
    res = client.post(
        f"/api/v1/finance/portal/my-invoices/{sample_invoice_a.id}/payment-proof",
        data={"amount": "1000", "utr": "UTR-ISO-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", valid_pdf, "application/pdf")},
        headers=auth_headers_client_b,
    )
    assert res.status_code == 403


def test_payment_proof_full_journey_and_trial_balance(client, auth_headers_client_a, auth_headers_finance, sample_invoice_a):
    valid_pdf = io.BytesIO(b"%PDF-1.4\n%valid-proof\n")
    up = client.post(
        f"/api/v1/finance/portal/my-invoices/{sample_invoice_a.id}/payment-proof",
        data={"amount": "500", "utr": "UTR-E2E-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", valid_pdf, "application/pdf")},
        headers=auth_headers_client_a,
    )
    assert up.status_code == 200
    proof_id = up.json()["proof_id"]

    # Duplicate UTR must be rejected with 409
    dup = client.post(
        f"/api/v1/finance/portal/my-invoices/{sample_invoice_a.id}/payment-proof",
        data={"amount": "500", "utr": "UTR-E2E-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", io.BytesIO(b"%PDF-1.4\n%dup\n"), "application/pdf")},
        headers=auth_headers_client_a,
    )
    assert dup.status_code == 409

    # Finance approves proof
    app = client.post(
        f"/api/v1/finance/payment-proofs/{proof_id}/verify",
        json={"action": "approve"},
        headers=auth_headers_finance,
    )
    assert app.status_code == 200
    assert app.json()["journal_balanced"] is True

    # Re-approving same proof must fail
    re_app = client.post(
        f"/api/v1/finance/payment-proofs/{proof_id}/verify",
        json={"action": "approve"},
        headers=auth_headers_finance,
    )
    assert re_app.status_code == 404

    # Trial balance must remain balanced
    tb = client.get("/api/v1/finance/trial-balance", headers=auth_headers_finance)
    assert tb.status_code == 200
    assert tb.json()["balanced"] is True
    assert tb.json()["difference"] == 0
