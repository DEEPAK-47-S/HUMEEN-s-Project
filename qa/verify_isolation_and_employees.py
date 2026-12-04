import json
import urllib.request
import urllib.error

BASE_URL = "https://fastapi-backend-production-d56af28a.up.railway.app/api/v1"
with open("qa/.qa_credentials.json", "r", encoding="utf-8") as f:
    creds = json.load(f)["accounts"]

def req(method, path, token=None, data=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"detail": raw}

def login(key):
    acc = creds[key]
    st, res = req("POST", "/auth/login", data={"email": acc["email"], "password": acc["password"]})
    assert st == 200, f"Login failed for {key}: {st} {res}"
    return res["access_token"]

def main():
    founder_tok = login("founder")
    emp_a_tok = login("employee_a")
    emp_b_tok = login("employee_b")
    client_a_tok = login("client_a")
    client_b_tok = login("client_b")
    demo_tok = login("demo_viewer")

    _, emps = req("GET", "/employees", token=founder_tok)
    arun = next((e for e in emps if "Arun" in (e.get("first_name") or "") or e.get("email") == "qa.employee.a@example.com"), None)
    priya = next((e for e in emps if "Priya" in (e.get("first_name") or "") or e.get("email") == "qa.employee.b@example.com"), None)
    print("Employee A in DB:", bool(arun), arun.get("employee_code") if arun else None)
    print("Employee B in DB:", bool(priya), priya.get("employee_code") if priya else None)

    # Employee A vs Employee B isolation (IDOR)
    if priya:
        st_360, _ = req("GET", f"/employees/{priya['id']}/360", token=emp_a_tok)
        st_docs, _ = req("GET", f"/employees/{priya['id']}/documents", token=emp_a_tok)
        print(f"Employee A -> Employee B /360: {st_360} (expected 403)")
        print(f"Employee A -> Employee B /documents: {st_docs} (expected 403)")
    if arun:
        st_360_b, _ = req("GET", f"/employees/{arun['id']}/360", token=emp_b_tok)
        st_docs_b, _ = req("GET", f"/employees/{arun['id']}/documents", token=emp_b_tok)
        print(f"Employee B -> Employee A /360: {st_360_b} (expected 403)")
        print(f"Employee B -> Employee A /documents: {st_docs_b} (expected 403)")

    # DEMO_VIEWER write block
    st_demo_write, _ = req("POST", "/crm/leads", token=demo_tok, data={"company_name": "ShouldFail"})
    print(f"DEMO_VIEWER POST /crm/leads: {st_demo_write} (expected 403)")

    # Client A/B cannot access founder-analytics or employees
    st_ca_emp, _ = req("GET", "/employees", token=client_a_tok)
    st_cb_fa, _ = req("GET", "/dashboard/founder-analytics?period=monthly", token=client_b_tok)
    print(f"Client A GET /employees: {st_ca_emp} (expected 403)")
    print(f"Client B GET /founder-analytics: {st_cb_fa} (expected 403)")

if __name__ == "__main__":
    main()
