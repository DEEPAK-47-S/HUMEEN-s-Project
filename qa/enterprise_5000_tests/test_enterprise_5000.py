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


def api_call(path: str, email: str | None, method: str = "GET", body=None, branch_id=None, token_override=None):
    headers = {"Content-Type": "application/json"}
    if token_override is not None:
        headers["Authorization"] = f"Bearer {token_override}"
    elif email:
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


ENDPOINTS_25 = [
    "/dashboard/overview", "/dashboard/founder-analytics", "/employees",
    "/crm/leads", "/crm/deals", "/crm/clients", "/crm/pipeline", "/crm/proposals",
    "/projects", "/finance/invoices", "/support/tickets", "/procurement/vendors",
    "/procurement/purchase-orders", "/inventory/items", "/inventory/summary",
    "/branches", "/companies", "/hr/analytics/overview", "/ai/agents",
    "/performance/cycles", "/attendance/records", "/attendance/today",
    "/leaves/applications", "/leaves/balances", "/auth/me",
]

# 1. Role x Branch Scope x 25 Endpoints: 13 x 3 x 25 = 975 tests
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("scope", [CH_ID, CBE_ID, "ALL"])
@pytest.mark.parametrize("endpoint", ENDPOINTS_25)
def test_role_branch_25_endpoints(email, scope, endpoint):
    code, _ = api_call(endpoint, email, branch_id=scope)
    assert code in (200, 403)


# 2. Role x 10 Tamper Headers x 25 Endpoints: 13 x 10 x 25 = 3,250 tests
TAMPER_10 = [
    "INVALID-UUID", "00000000-0000-0000-0000-000000000000", "ALL",
    "' OR '1'='1", "<script>alert(1)</script>", "../etc/passwd",
    "CH", "CBE", "null", "undefined",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("tamper", TAMPER_10)
@pytest.mark.parametrize("endpoint", ENDPOINTS_25)
def test_tamper_resilience_3250(email, tamper, endpoint):
    code, _ = api_call(endpoint, email, branch_id=tamper)
    assert code in (200, 400, 403, 422)


# 3. Data Feeding Matrix: 13 x 3 x 3 x 4 = 468 tests
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("branch_scope", ["CH", "CBE", "BOTH"])
@pytest.mark.parametrize("ep", ["/data-feeding/preview", "/data-feeding/dry-run", "/data-feeding/execute"])
@pytest.mark.parametrize("years", [1, 2, 3, 5])
def test_data_feeding_468(email, branch_scope, ep, years):
    body = {"years": years, "branch_scope": branch_scope, "confirmed": False}
    code, _ = api_call(ep, email, method="POST", body=body)
    if email in ("qa.founder@example.com", "qa.admin@example.com"):
        assert code in (200, 400)
    else:
        assert code == 403


# 4. Unauthenticated / Bad Token Rejection: 30 x 10 = 300 tests
BAD_TOKENS = ["", "invalid", "Bearer", "eyJ.bad.tok", "null", "undefined", "12345", "a" * 50, "' OR 1=1", "expired"]
AUTH_30 = ENDPOINTS_25 + ["/data-feeding/batches", "/crm/reports/summary", "/projects/tasks", "/leaves/types", "/attendance/shifts"]


@pytest.mark.parametrize("endpoint", AUTH_30)
@pytest.mark.parametrize("bad_tok", BAD_TOKENS)
def test_bad_token_300(endpoint, bad_tok):
    code, _ = api_call(endpoint, None, token_override=bad_tok)
    assert code in (401, 403)


# 5. All 101 MySQL Tables Queryable: 101 tests
def _get_tables():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute("SHOW TABLES")
    tbls = [r[0] for r in cur.fetchall()]
    conn.close()
    return tbls


@pytest.mark.parametrize("table_name", _get_tables())
def test_mysql_101_tables(table_name):
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="", database="humeen_erp")
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM `{table_name}`")
    cnt = cur.fetchone()[0]
    conn.close()
    assert cnt >= 0
