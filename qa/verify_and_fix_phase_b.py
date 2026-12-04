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
        with urllib.request.urlopen(r, timeout=25) as resp:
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

    _, branches = req("GET", "/branches", token=founder_tok)
    cbe = next((b for b in branches if b.get("code") == "CBE"), branches[0])

    _, emps = req("GET", "/employees", token=founder_tok)
    arun = next((e for e in emps if "Arun" in (e.get("first_name") or "") or e.get("email") == "qa.employee.a@example.com"), None)
    if not arun:
        st, res = req("POST", "/employees", token=founder_tok, data={
            "first_name": "Arun",
            "last_name": "Kumar",
            "email": "qa.employee.a@example.com",
            "branch_id": cbe["id"],
            "designation": "Software Developer",
            "employment_status": "Active",
        })
        print("Created Employee A:", st, res.get("employee_code") if isinstance(res, dict) else res)
        arun = res if st in (200, 201) else None
    else:
        print("Employee A already exists:", arun.get("employee_code"))

    priya = next((e for e in emps if "Priya" in (e.get("first_name") or "") or e.get("email") == "qa.employee.b@example.com"), None)
    print("Employee B exists:", bool(priya), priya.get("employee_code") if priya else None)

    # Mutual IDOR checks
    if priya:
        st1, _ = req("GET", f"/employees/{priya['id']}/360", token=emp_a_tok)
        st2, _ = req("GET", f"/employees/{priya['id']}/documents", token=emp_a_tok)
        print(f"Emp A -> Emp B /360: {st1}, /documents: {st2}")
    if arun and isinstance(arun, dict) and arun.get("id"):
        st3, _ = req("GET", f"/employees/{arun['id']}/360", token=emp_b_tok)
        st4, _ = req("GET", f"/employees/{arun['id']}/documents", token=emp_b_tok)
        print(f"Emp B -> Emp A /360: {st3}, /documents: {st4}")

    # Client A/B checks
    st5, _ = req("GET", "/employees", token=client_a_tok)
    st6, _ = req("GET", "/dashboard/founder-analytics?period=monthly", token=client_b_tok)
    print(f"Client A -> /employees: {st5}, Client B -> /founder-analytics: {st6}")

if __name__ == "__main__":
    main()
