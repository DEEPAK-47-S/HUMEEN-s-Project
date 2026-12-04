import json
import uuid
import urllib.request
import urllib.error
import pymysql
import pytest

BASE = "http://127.0.0.1:8000/api/v1"

with open("qa/.qa_credentials.json") as f:
    ACCOUNTS = json.load(f)["accounts"]

EMAIL_TO_PWD = {v["email"]: v["password"] for v in ACCOUNTS.values()}
TOKENS = {}


def get_token(email: str) -> str:
    if email not in TOKENS:
        req = urllib.request.Request(
            f"{BASE}/auth/login",
            data=json.dumps({"email": email, "password": EMAIL_TO_PWD[email]}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            TOKENS[email] = json.loads(r.read().decode())["access_token"]
    return TOKENS[email]


def api_call(path: str, email: str, method: str = "GET", body=None, branch_id=None):
    headers = {"Authorization": f"Bearer {get_token(email)}", "Content-Type": "application/json"}
    if branch_id:
        headers["X-Branch-Id"] = branch_id
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        return e.code, None


def test_executive_analytics_sql_reconciliation():
    code, data = api_call("/dashboard/overview", "qa.founder@example.com", branch_id="ALL")
    assert code == 200
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM employees")
    assert data["metrics"]["total_employees"] == cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM projects")
    assert data["metrics"]["total_projects"] == cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM leads")
    assert data["metrics"]["total_leads"] == cur.fetchone()[0]
    conn.close()


def test_founder_analytics_endpoint_live():
    code, data = api_call("/dashboard/founder-analytics", "qa.founder@example.com", branch_id="ALL")
    assert code == 200
    assert data is not None


def test_client_a_b_support_ticket_isolation():
    tag = f"QA-TKT-{uuid.uuid4().hex[:8]}"
    c, tkt = api_call(
        "/support/tickets",
        "qa.client.a@example.com",
        method="POST",
        body={"title": tag, "description": "Isolated client A ticket", "priority": "MEDIUM"},
    )
    assert c in (200, 201)
    tid = tkt["id"]
    try:
        c_b, _ = api_call(f"/support/tickets/{tid}", "qa.client.b@example.com")
        assert c_b in (403, 404)
    finally:
        conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
        cur = conn.cursor()
        cur.execute("DELETE FROM support_tickets WHERE id = %s", (tid,))
        conn.commit()
        conn.close()
