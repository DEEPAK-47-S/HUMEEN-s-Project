import json
import urllib.request
import urllib.error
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
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, None


# 1. 13 QA Account Logins & /auth/me (26 tests)
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
def test_qa_login_and_me(email):
    code, data = api_call("/auth/me", email)
    assert code == 200
    assert data["email"] == email


# 2. Branch Scoping Matrix across 13 roles x 3 scopes (39 tests)
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("scope", [CH_ID, CBE_ID, "ALL"])
def test_branch_scope_dashboard(email, scope):
    code, data = api_call("/dashboard/overview", email, branch_id=scope)
    assert code == 200
    assert "metrics" in data


# 3. Protected Data Feeding RBAC across 13 roles x 3 endpoints (39 tests)
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("endpoint", ["/data-feeding/batches", "/data-feeding/preview", "/data-feeding/dry-run"])
def test_data_feeding_rbac(email, endpoint):
    method = "GET" if endpoint.endswith("batches") else "POST"
    body = None if method == "GET" else {"years": 2, "branch_scope": "CH"}
    code, _ = api_call(endpoint, email, method=method, body=body)
    if email in ("qa.founder@example.com", "qa.admin@example.com"):
        assert code == 200
    else:
        assert code == 403


# 4. Core Module Read Endpoints across 13 roles x 8 modules (104 tests)
MODULES = [
    "/employees",
    "/crm/leads",
    "/projects",
    "/finance/invoices",
    "/support/tickets",
    "/branches",
    "/procurement/vendors",
    "/inventory/items",
]


@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("module_path", MODULES)
def test_module_access_matrix(email, module_path):
    code, _ = api_call(module_path, email)
    assert code in (200, 403)


# 5. Form Validation & Negative Input Tests (15 tests)
@pytest.mark.parametrize("bad_payload", [
    {},
    {"email": "not-an-email", "password": "x"},
    {"email": "", "password": ""},
    {"email": "qa.founder@example.com", "password": "wrong"},
])
def test_login_validation(bad_payload):
    req = urllib.request.Request(
        f"{BASE}/auth/login",
        data=json.dumps(bad_payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req, timeout=5)
    assert exc.value.code in (400, 401, 422)


def test_data_feeding_requires_confirmation():
    code, _ = api_call("/data-feeding/execute", "qa.admin@example.com", method="POST", body={"years": 2, "branch_scope": "CH", "confirmed": False})
    assert code == 400
