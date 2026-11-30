import pytest
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _get_auth_headers(email="founder@humeen.com", password="founder12345"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# =============================================================================
# 1. FINANCE REST API TESTS
# =============================================================================

def test_finance_api_complete_workflow():
    founder_hdr = _get_auth_headers("founder@humeen.com", "founder12345")
    emp_hdr = _get_auth_headers("kavitha.r@humeen.com", "humeen12345")

    # 1. Employee role should be forbidden from accessing Finance summary (403)
    emp_res = client.get("/api/v1/finance/summary", headers=emp_hdr)
    assert emp_res.status_code == 403

    # 2. Founder can access Finance summary (200)
    summary_res = client.get("/api/v1/finance/summary", headers=founder_hdr)
    assert summary_res.status_code == 200
    sum_data = summary_res.json()
    assert "total_receivables" in sum_data
    assert "net_operating_cash" in sum_data

    # 3. Create Draft Invoice
    inv_payload = {
        "client_name": "Zoho Enterprise Cloud",
        "due_days": 30,
        "place_of_supply": "Tamil Nadu",
        "is_interstate": False,
        "notes": "FastAPI Stage I Integration",
        "items": [
            {
                "description": "Cloud Microservices API Architecture",
                "hsn_sac_code": "998313",
                "quantity": 1.0,
                "unit_price": 250000.0,
                "tax_rate": 18.0,
            }
        ],
    }
    create_res = client.post("/api/v1/finance/invoices", json=inv_payload, headers=founder_hdr)
    assert create_res.status_code == 201, create_res.text
    inv = create_res.json()
    assert inv["status"] == "Draft"
    assert inv["client_name"] == "Zoho Enterprise Cloud"
    assert float(inv["subtotal"]) == 250000.0
    assert float(inv["tax_amount"]) == 45000.0  # 18% of 250,000
    assert float(inv["total_amount"]) == 295000.0
    inv_id = inv["id"]

    # 4. List Invoices with filter
    list_res = client.get("/api/v1/finance/invoices?status=draft", headers=founder_hdr)
    assert list_res.status_code == 200
    assert any(i["id"] == inv_id for i in list_res.json()["invoices"])

    # 5. Get Invoice Details
    detail_res = client.get(f"/api/v1/finance/invoices/{inv_id}", headers=founder_hdr)
    assert detail_res.status_code == 200
    assert detail_res.json()["invoice_number"] == inv["invoice_number"]
    assert len(detail_res.json()["items"]) == 1

    # 6. Update Draft Invoice
    update_res = client.put(f"/api/v1/finance/invoices/{inv_id}", json={"notes": "Updated draft notes"}, headers=founder_hdr)
    assert update_res.status_code == 200
    assert update_res.json()["notes"] == "Updated draft notes"

    # 7. Attempt Payment on Draft Invoice -> MUST FAIL with 400
    bad_pay_res = client.post(
        f"/api/v1/finance/invoices/{inv_id}/payments",
        json={"amount": 50000.0, "payment_mode": "NEFT"},
        headers=founder_hdr,
    )
    assert bad_pay_res.status_code == 400
    assert "Draft" in bad_pay_res.json()["detail"]

    # 8. Level B Approval -> Transition to Issued
    # Employee cannot approve (403)
    emp_app_res = client.post(f"/api/v1/finance/invoices/{inv_id}/approve", headers=emp_hdr)
    assert emp_app_res.status_code == 403

    # Founder approves -> 200
    app_res = client.post(f"/api/v1/finance/invoices/{inv_id}/approve", json={"notes": "Approved by Founder"}, headers=founder_hdr)
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "Issued"

    # 9. Record Payment on Issued Invoice
    pay_res = client.post(
        f"/api/v1/finance/invoices/{inv_id}/payments",
        json={"amount": 100000.0, "payment_mode": "NEFT", "reference_number": "NEFT-API-001"},
        headers=founder_hdr,
    )
    assert pay_res.status_code == 201
    pay_data = pay_res.json()
    assert float(pay_data["amount"]) == 100000.0

    # Verify balance reduced
    detail2_res = client.get(f"/api/v1/finance/invoices/{inv_id}", headers=founder_hdr)
    assert float(detail2_res.json()["balance_due"]) == 195000.0
    assert detail2_res.json()["status"] == "Partially Paid"

    # 10. List Payments for this Invoice
    pays_res = client.get(f"/api/v1/finance/invoices/{inv_id}/payments", headers=founder_hdr)
    assert pays_res.status_code == 200
    assert len(pays_res.json()) >= 1

    # 11. Check Cash Flow Entry Created
    cf_res = client.get("/api/v1/finance/cash-flow", headers=founder_hdr)
    assert cf_res.status_code == 200
    assert any(cf["reference_id"] == pay_data["payment_number"] for cf in cf_res.json())


# =============================================================================
# 2. SUPPORT REST API TESTS
# =============================================================================

def test_support_api_complete_workflow():
    founder_hdr = _get_auth_headers("founder@humeen.com", "founder12345")
    emp_hdr = _get_auth_headers("kavitha.r@humeen.com", "humeen12345")

    # 1. Support Summary
    sum_res = client.get("/api/v1/support/summary", headers=founder_hdr)
    assert sum_res.status_code == 200
    assert "total_tickets" in sum_res.json()

    # 2. Create Ticket as Employee
    tkt_payload = {
        "title": "VPN DNS resolution intermittent on Coimbatore subnet",
        "category": "IT",
        "priority": "HIGH",
        "description": "Internal DNS fails to resolve git.humeen.internal",
    }
    create_res = client.post("/api/v1/support/tickets", json=tkt_payload, headers=emp_hdr)
    assert create_res.status_code == 201
    tkt = create_res.json()
    assert tkt["status"] == "OPEN"
    assert tkt["priority"] == "HIGH"
    assert tkt["ticket_number"].startswith("SUP-")
    tkt_id = tkt["id"]

    # 3. List Tickets
    list_res = client.get("/api/v1/support/tickets?status=open", headers=emp_hdr)
    assert list_res.status_code == 200
    assert any(t["id"] == tkt_id for t in list_res.json()["tickets"])

    # 4. Add Comment
    comment_res = client.post(
        f"/api/v1/support/tickets/{tkt_id}/comments",
        json={"message": "DNS cache flushed on secondary router.", "is_internal": True},
        headers=founder_hdr,
    )
    assert comment_res.status_code == 201
    assert comment_res.json()["message"] == "DNS cache flushed on secondary router."

    # 5. Get Ticket Details (including comment)
    detail_res = client.get(f"/api/v1/support/tickets/{tkt_id}", headers=founder_hdr)
    assert detail_res.status_code == 200
    assert len(detail_res.json()["comments"]) == 1

    # 6. Update Status to IN_PROGRESS
    prog_res = client.patch(f"/api/v1/support/tickets/{tkt_id}", json={"status": "IN_PROGRESS"}, headers=founder_hdr)
    assert prog_res.status_code == 200
    assert prog_res.json()["status"] == "IN_PROGRESS"

    # 7. Resolve Ticket
    resolve_res = client.patch(
        f"/api/v1/support/tickets/{tkt_id}",
        json={"status": "RESOLVED", "resolution_notes": "Upstream route table corrected."},
        headers=founder_hdr,
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "RESOLVED"
    assert resolve_res.json()["resolved_at"] is not None


# =============================================================================
# 3. PROCUREMENT REST API TESTS
# =============================================================================

def test_procurement_api_complete_workflow():
    founder_hdr = _get_auth_headers("founder@humeen.com", "founder12345")
    emp_hdr = _get_auth_headers("kavitha.r@humeen.com", "humeen12345")

    # 1. Summary
    sum_res = client.get("/api/v1/procurement/summary", headers=founder_hdr)
    assert sum_res.status_code == 200
    assert "total_vendors" in sum_res.json()

    # 2. Create Vendor
    vendor_payload = {
        "name": "Tata Communications Ltd",
        "gstin": "33AAACT1234F1Z8",
        "contact_person": "R. Anand",
        "email": "anand@tatacomm.com",
        "phone": "+91 9840112233",
    }
    v_res = client.post("/api/v1/procurement/vendors", json=vendor_payload, headers=founder_hdr)
    assert v_res.status_code == 201
    assert v_res.json()["name"] == "Tata Communications Ltd"

    # 3. List Vendors
    vl_res = client.get("/api/v1/procurement/vendors", headers=founder_hdr)
    assert vl_res.status_code == 200
    assert any(v["name"] == "Tata Communications Ltd" for v in vl_res.json())

    # 4. Create Purchase Request
    pr_payload = {
        "title": "Dedicated 1Gbps Lease Line for Chennai Data Center",
        "vendor_name": "Tata Communications Ltd",
        "estimated_budget": 420000.0,
        "justification": "Primary data pipeline interconnect",
        "items": [
            {
                "description": "Annual 1Gbps ILL Subscription",
                "quantity": 1.0,
                "estimated_unit_price": 420000.0,
            }
        ],
    }
    pr_res = client.post("/api/v1/procurement/purchase-requests", json=pr_payload, headers=founder_hdr)
    assert pr_res.status_code == 201
    pr = pr_res.json()
    assert pr["status"] == "SUBMITTED"
    pr_id = pr["id"]

    # 5. List Purchase Requests
    pr_list_res = client.get("/api/v1/procurement/purchase-requests", headers=founder_hdr)
    assert pr_list_res.status_code == 200
    assert any(p["id"] == pr_id for p in pr_list_res.json()["requests"])

    # 6. Approve PR -> Generates Purchase Order (PO)
    # Employee cannot approve PR (403)
    emp_app_res = client.post(f"/api/v1/procurement/purchase-requests/{pr_id}/approve", headers=emp_hdr)
    assert emp_app_res.status_code == 403

    # Founder approves PR -> 200 and PO generated
    po_res = client.post(f"/api/v1/procurement/purchase-requests/{pr_id}/approve", json={"notes": "Approved"}, headers=founder_hdr)
    assert po_res.status_code == 200
    po = po_res.json()
    assert po["status"] == "ISSUED"
    assert po["po_number"].startswith("PO-")
    assert float(po["total_amount"]) == 420000.0
    po_id = po["id"]

    # 7. List Purchase Orders
    po_list_res = client.get("/api/v1/procurement/purchase-orders", headers=founder_hdr)
    assert po_list_res.status_code == 200
    assert any(p["id"] == po_id for p in po_list_res.json())


# =============================================================================
# 4. INVENTORY REST API TESTS
# =============================================================================

def test_inventory_api_complete_workflow():
    founder_hdr = _get_auth_headers("founder@humeen.com", "founder12345")

    # 1. Inventory Summary
    sum_res = client.get("/api/v1/inventory/summary", headers=founder_hdr)
    assert sum_res.status_code == 200
    assert "total_items" in sum_res.json()
    assert "inventory_valuation" in sum_res.json()

    # 2. Create Inventory Item
    item_payload = {
        "item_code": "SSD-NVME-2TB",
        "name": "Samsung 990 Pro 2TB NVMe PCIe 4.0 SSD",
        "category": "Storage",
        "unit": "Pcs",
        "current_stock": 0,
        "reorder_level": 5,
        "unit_cost": 16500.0,
    }
    item_res = client.post("/api/v1/inventory/items", json=item_payload, headers=founder_hdr)
    assert item_res.status_code == 201
    item = item_res.json()
    assert item["item_code"] == "SSD-NVME-2TB"
    assert item["current_stock"] == 0

    # 3. Stock IN (+20 units)
    in_res = client.post(
        "/api/v1/inventory/movement",
        json={"item_code": "SSD-NVME-2TB", "movement_type": "IN", "quantity": 20, "notes": "PO Delivery"},
        headers=founder_hdr,
    )
    assert in_res.status_code == 201
    assert in_res.json()["movement_type"] == "IN"
    assert in_res.json()["quantity"] == 20

    # Check updated current stock is 20
    detail_res = client.get(f"/api/v1/inventory/items/{item['id']}", headers=founder_hdr)
    assert detail_res.status_code == 200
    assert detail_res.json()["current_stock"] == 20

    # 4. Stock OUT (-8 units)
    out_res = client.post(
        "/api/v1/inventory/movement",
        json={"item_code": "SSD-NVME-2TB", "movement_type": "OUT", "quantity": 8, "notes": "Workstation upgrades"},
        headers=founder_hdr,
    )
    assert out_res.status_code == 201
    detail2_res = client.get(f"/api/v1/inventory/items/{item['id']}", headers=founder_hdr)
    assert detail2_res.json()["current_stock"] == 12

    # 5. Over-dispatch (Attempting to dispatch 30 when only 12 in stock) -> MUST FAIL with 400
    bad_out_res = client.post(
        "/api/v1/inventory/movement",
        json={"item_code": "SSD-NVME-2TB", "movement_type": "OUT", "quantity": 30},
        headers=founder_hdr,
    )
    assert bad_out_res.status_code == 400
    assert "Insufficient stock" in bad_out_res.json()["detail"]

    # Stock must remain 12
    detail3_res = client.get(f"/api/v1/inventory/items/{item['id']}", headers=founder_hdr)
    assert detail3_res.json()["current_stock"] == 12

    # 6. List Movements
    mov_list_res = client.get("/api/v1/inventory/movements", headers=founder_hdr)
    assert mov_list_res.status_code == 200
    assert len(mov_list_res.json()) >= 2
