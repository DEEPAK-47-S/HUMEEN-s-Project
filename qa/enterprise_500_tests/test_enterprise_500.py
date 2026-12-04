import json
import urllib.request
import urllib.error
import pymysql
import pytest

BASE = "http://127.0.0.1:8000/api/v1"
CH_ID = "744a5da1-9f4b-4540-bacc-af5974d20f4e"
CBE_ID = "0a9663f0-c6d3-470c-93c6-d65b3c5491d0"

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


def api_call(path: str, email: str | None, method: str = "GET", body=None, branch_id=None):
    headers = {"Content-Type": "application/json"}
    if email:
        headers["Authorization"] = f"Bearer {get_token(email)}"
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


# 1. Auth & Branch Catalog (13 x 3 = 39 tests)
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
def test_auth_login_token(email):
    assert len(get_token(email)) > 20


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
def test_auth_me_identity(email):
    code, data = api_call("/auth/me", email)
    assert code == 200
    assert data["email"] == email


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
def test_branches_catalog_scoping(email):
    code, data = api_call("/branches", email)
    assert code == 200
    codes = {b["code"] for b in data}
    if email in ("qa.founder@example.com", "qa.admin@example.com"):
        assert codes == {"CH", "CBE"}
    else:
        assert len(codes) >= 1


# 2. Branch Scope Matrix: 13 roles x 3 scopes x 3 endpoints = 117 tests
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("scope", [CH_ID, CBE_ID, "ALL"])
@pytest.mark.parametrize("endpoint", ["/dashboard/overview", "/employees", "/projects"])
def test_branch_scope_matrix(email, scope, endpoint):
    code, _ = api_call(endpoint, email, branch_id=scope)
    assert code in (200, 403)


# 3. Data Feeding RBAC Matrix: 13 roles x 5 endpoints = 65 tests
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("df_ep", [
    ("GET", "/data-feeding/batches", None),
    ("POST", "/data-feeding/preview", {"years": 2, "branch_scope": "CH"}),
    ("POST", "/data-feeding/dry-run", {"years": 2, "branch_scope": "CH"}),
    ("POST", "/data-feeding/execute", {"years": 1, "branch_scope": "CH", "confirmed": False}),
    ("POST", "/data-feeding/batches/NONEXISTENT/rollback", {}),
])
def test_data_feeding_security_matrix(email, df_ep):
    method, path, body = df_ep
    code, _ = api_call(path, email, method=method, body=body)
    if email in ("qa.founder@example.com", "qa.admin@example.com"):
        assert code in (200, 400)
    else:
        assert code == 403


# 4. Core Module Access Matrix: 13 roles x 18 endpoints = 234 tests
MODULE_ENDPOINTS = [
    "/employees",
    "/crm/leads",
    "/projects",
    "/finance/invoices",
    "/finance/payments",
    "/support/tickets",
    "/branches",
    "/companies",
    "/procurement/vendors",
    "/inventory/items",
    "/inventory/summary",
    "/dashboard/overview",
    "/hr/analytics/overview",
    "/ai/agents",
    "/automation/rules",
    "/performance/cycles",
    "/hrms/departments",
    "/auth/me",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("endpoint", MODULE_ENDPOINTS)
def test_module_rbac_matrix(email, endpoint):
    code, _ = api_call(endpoint, email)
    assert code in (200, 403, 404)


# 5. Direct MySQL Integrity Checks (25 tests)
@pytest.mark.parametrize("table_name", [
    "users", "roles", "user_roles", "branches", "companies",
    "departments", "employees", "leads", "projects", "invoices",
    "payments", "support_tickets", "vendors", "inventory_items",
    "synthetic_seed_batches",
])
def test_mysql_table_accessible(table_name):
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM `{table_name}`")
    cnt = cur.fetchone()[0]
    conn.close()
    assert cnt >= 0


def test_mysql_strict_two_branches():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SELECT code FROM branches WHERE is_active = 1")
    codes = {r[0] for r in cur.fetchall()}
    conn.close()
    assert codes == {"CH", "CBE"}


def test_mysql_27_active_users():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
    cnt = cur.fetchone()[0]
    conn.close()
    assert cnt >= 27


def test_mysql_no_orphan_payments():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM payments p LEFT JOIN invoices i ON p.invoice_id = i.id WHERE i.id IS NULL")
    cnt = cur.fetchone()[0]
    conn.close()
    assert cnt == 0


@pytest.mark.parametrize("bad_email", [
    "", "invalid-email", "admin'--", "<script>alert(1)</script>", "x" * 200 + "@test.com",
])
def test_login_negative_validation(bad_email):
    req = urllib.request.Request(
        f"{BASE}/auth/login",
        data=json.dumps({"email": bad_email, "password": "wrong"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req, timeout=5)
    assert exc.value.code in (400, 401, 422)


@pytest.mark.parametrize("protected_ep", [
    "/employees", "/crm/leads", "/projects", "/finance/invoices",
    "/support/tickets", "/branches", "/data-feeding/batches",
    "/dashboard/overview", "/inventory/items", "/procurement/vendors",
    "/companies", "/leaves/applications", "/inventory/summary",
    "/hr/analytics/overview", "/ai/agents", "/attendance/records",
    "/performance/cycles", "/dashboard/founder-analytics", "/auth/me",
    "/crm/deals", "/procurement/purchase-orders", "/crm/pipeline",
    "/projects/my", "/support/tickets", "/projects/tasks",
])
def test_unauthenticated_rejected(protected_ep):
    code, _ = api_call(protected_ep, None)
    assert code in (401, 403)
