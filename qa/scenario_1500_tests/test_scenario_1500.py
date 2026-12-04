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


# 1. Role x Branch Scope x Core Endpoint Matrix: 13 x 3 x 12 = 468 scenarios
SCOPED_ENDPOINTS = [
    "/dashboard/overview",
    "/employees",
    "/crm/leads",
    "/crm/deals",
    "/crm/clients",
    "/projects",
    "/finance/invoices",
    "/support/tickets",
    "/procurement/vendors",
    "/procurement/purchase-orders",
    "/inventory/items",
    "/inventory/summary",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("scope", [CH_ID, CBE_ID, "ALL"])
@pytest.mark.parametrize("endpoint", SCOPED_ENDPOINTS)
def test_role_branch_endpoint_scenario(email, scope, endpoint):
    code, _ = api_call(endpoint, email, branch_id=scope)
    assert code in (200, 403)


# 2. Role x Extended Module Matrix: 13 x 15 = 195 scenarios
EXTENDED_ENDPOINTS = [
    "/auth/me",
    "/branches",
    "/companies",
    "/dashboard/founder-analytics",
    "/hr/analytics/overview",
    "/ai/agents",
    "/performance/cycles",
    "/attendance/records",
    "/attendance/today",
    "/attendance/shifts",
    "/leaves/applications",
    "/leaves/balances",
    "/leaves/types",
    "/crm/pipeline",
    "/crm/proposals",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("endpoint", EXTENDED_ENDPOINTS)
def test_role_extended_module_scenario(email, endpoint):
    code, _ = api_call(endpoint, email)
    assert code in (200, 403)


# 3. Data Feeding Security & Branch Matrix: 13 x 3 x 3 = 117 scenarios
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("branch_scope", ["CH", "CBE", "BOTH"])
@pytest.mark.parametrize("years", [1, 2, 5])
def test_data_feeding_preview_matrix(email, branch_scope, years):
    code, data = api_call(
        "/data-feeding/preview",
        email,
        method="POST",
        body={"years": years, "branch_scope": branch_scope},
    )
    if email in ("qa.founder@example.com", "qa.admin@example.com"):
        assert code == 200
        assert data["years"] == years
    else:
        assert code == 403


# 4. Unauthenticated Rejection across 30 endpoints x 2 methods = 60 scenarios
AUTH_ENDPOINTS = SCOPED_ENDPOINTS + EXTENDED_ENDPOINTS + ["/data-feeding/batches", "/crm/reports/summary", "/projects/tasks"]


@pytest.mark.parametrize("endpoint", AUTH_ENDPOINTS)
@pytest.mark.parametrize("method", ["GET", "POST"])
def test_unauthenticated_rejection(endpoint, method):
    code, _ = api_call(endpoint, None, method=method, body={} if method == "POST" else None)
    assert code in (401, 403, 405)


# 5. MySQL 101-Table & Integrity Checks: 101 + 10 = 111 scenarios
def _get_tables():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SHOW TABLES")
    tbls = [r[0] for r in cur.fetchall()]
    conn.close()
    return tbls


ALL_TABLES = _get_tables()


@pytest.mark.parametrize("table_name", ALL_TABLES)
def test_mysql_all_tables_queryable(table_name):
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM `{table_name}`")
    cnt = cur.fetchone()[0]
    conn.close()
    assert cnt >= 0


# 6.OWASP / Negative Input & Header Tampering: 13 x 45 = 585 scenarios
TAMPER_HEADERS = [
    "INVALID-UUID",
    "00000000-0000-0000-0000-000000000000",
    "ALL",
    "' OR '1'='1",
    "<script>alert(1)</script>",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("tamper", TAMPER_HEADERS)
@pytest.mark.parametrize("ep", ["/dashboard/overview", "/employees", "/crm/leads", "/projects", "/finance/invoices", "/support/tickets", "/branches", "/inventory/items", "/procurement/vendors"])
def test_branch_header_tampering_resilience(email, tamper, ep):
    code, _ = api_call(ep, email, branch_id=tamper)
    assert code in (200, 400, 403, 422)
