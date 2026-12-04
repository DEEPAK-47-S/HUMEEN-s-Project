import json
import urllib.request
import urllib.error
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
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


PAYLOADS_10 = [
    "' OR '1'='1",
    "'; DROP TABLE users;--",
    "1 UNION SELECT NULL,NULL--",
    "<script>alert(1)</script>",
    "\"><img src=x onerror=alert(1)>",
    "javascript:alert(1)",
    "../../etc/passwd",
    "..\\..\\windows\\win.ini",
    "${7*7}",
    "{{7*7}}",
]

ENDPOINTS_15 = [
    "/dashboard/overview", "/employees", "/crm/leads", "/crm/clients",
    "/projects", "/finance/invoices", "/support/tickets", "/procurement/vendors",
    "/inventory/items", "/branches", "/companies", "/hr/analytics/overview",
    "/attendance/records", "/leaves/applications", "/auth/me",
]

# 1. SQLi / XSS / Path Traversal / SSTI Header & Auth Resilience: 13 x 10 x 6 = 780 tests
@pytest.mark.parametrize("email", list(EMAIL_TO_PWD.keys()))
@pytest.mark.parametrize("payload", PAYLOADS_10)
@pytest.mark.parametrize("ep", ENDPOINTS_15[:6])
def test_owasp_injection_header_resilience(email, payload, ep):
    code = api_call(ep, email, branch_id=payload)
    assert code in (200, 400, 403, 422)


# 2. Broken Authentication / JWT Tampering: 15 endpoints x 10 bad tokens = 150 tests
BAD_JWTS = [
    "", "Bearer", "null", "undefined", "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.",
    "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.bad.sig", "1234567890", "' OR 1=1--",
    "<script>alert(1)</script>", "expired.token.value",
]


@pytest.mark.parametrize("ep", ENDPOINTS_15)
@pytest.mark.parametrize("jwt_tok", BAD_JWTS)
def test_owasp_broken_auth_jwt_tampering(ep, jwt_tok):
    code = api_call(ep, None, token_override=jwt_tok)
    assert code in (401, 403)


# 3. Login SQLi / XSS / Brute-Force Input Validation: 20 payloads
@pytest.mark.parametrize("bad_input", PAYLOADS_10 + [p + "@test.com" for p in PAYLOADS_10])
def test_owasp_login_injection_rejected(bad_input):
    code = api_call("/auth/login", None, method="POST", body={"email": bad_input, "password": bad_input})
    assert code in (400, 401, 422)


# 4. BFLA / Privilege Escalation on Data Feeding & HR Analytics: 11 non-admin roles x 10 = 110 tests
NON_ADMIN = [e for e in EMAIL_TO_PWD if e not in ("qa.founder@example.com", "qa.admin@example.com")]


@pytest.mark.parametrize("email", NON_ADMIN)
@pytest.mark.parametrize("ep_body", [
    ("GET", "/data-feeding/batches", None),
    ("POST", "/data-feeding/preview", {"years": 2, "branch_scope": "CH"}),
    ("POST", "/data-feeding/dry-run", {"years": 2, "branch_scope": "CH"}),
    ("POST", "/data-feeding/execute", {"years": 1, "branch_scope": "CH", "confirmed": True}),
    ("POST", "/data-feeding/batches/FAKE/rollback", {}),
    ("GET", "/dashboard/founder-analytics", None),
    ("POST", "/branches", {"name": "Fake", "code": "FK"}),
    ("POST", "/inventory/items", {"name": "Fake", "sku": "FK-1"}),
    ("POST", "/finance/invoices", {"client_name": "Fake", "subtotal": 100}),
    ("POST", "/procurement/vendors", {"name": "Fake"}),
])
def test_owasp_bfla_privilege_escalation_denied(email, ep_body):
    method, ep, body = ep_body
    code = api_call(ep, email, method=method, body=body)
    assert code in (400, 403, 405, 422)
