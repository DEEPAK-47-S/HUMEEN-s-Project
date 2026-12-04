import json
import os
import secrets
import urllib.request
import urllib.error

BASE_URL = "https://fastapi-backend-production-d56af28a.up.railway.app/api/v1"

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

def main():
    status, login_res = req("POST", "/auth/login", data={"email": "deepak@humeen.com", "password": "Admin@123"})
    assert status == 200, f"Founder login failed: {status} {login_res}"
    founder_token = login_res["access_token"]

    _, branches = req("GET", "/branches", token=founder_token)
    cbe_branch = next((b for b in branches if b.get("code") == "CBE"), branches[0])
    ch_branch = next((b for b in branches if b.get("code") == "CH"), branches[0])

    qa_accounts = [
        {"key": "founder", "email": "qa.founder@example.com", "full_name": "QA Founder", "role": "Founder", "branch_id": ch_branch["id"]},
        {"key": "admin", "email": "qa.admin@example.com", "full_name": "QA Super Admin", "role": "Super Admin", "branch_id": ch_branch["id"]},
        {"key": "branch_manager", "email": "qa.branchmanager@example.com", "full_name": "QA Branch Manager", "role": "Branch Manager", "branch_id": cbe_branch["id"]},
        {"key": "hr_manager", "email": "qa.hr@example.com", "full_name": "QA HR Manager", "role": "HR Manager", "branch_id": cbe_branch["id"]},
        {"key": "finance_manager", "email": "qa.finance@example.com", "full_name": "QA Finance Manager", "role": "Finance Manager", "branch_id": ch_branch["id"]},
        {"key": "sales_manager", "email": "qa.sales@example.com", "full_name": "QA Sales Manager", "role": "Sales Manager", "branch_id": ch_branch["id"]},
        {"key": "project_manager", "email": "qa.projectmanager@example.com", "full_name": "QA Project Manager", "role": "Project Manager", "branch_id": cbe_branch["id"]},
        {"key": "team_lead", "email": "qa.teamlead@example.com", "full_name": "QA Team Leader", "role": "Team Lead", "branch_id": cbe_branch["id"]},
        {"key": "employee_a", "email": "qa.employee.a@example.com", "full_name": "Arun Kumar", "role": "Employee", "branch_id": cbe_branch["id"]},
        {"key": "employee_b", "email": "qa.employee.b@example.com", "full_name": "Priya Sharma", "role": "Employee", "branch_id": cbe_branch["id"]},
        {"key": "client_a", "email": "qa.client.a@example.com", "full_name": "QA Client A", "role": "Client", "branch_id": ch_branch["id"]},
        {"key": "client_b", "email": "qa.client.b@example.com", "full_name": "QA Client B", "role": "Client", "branch_id": cbe_branch["id"]},
        {"key": "demo_viewer", "email": "qa.demoviewer@example.com", "full_name": "QA Demo Viewer", "role": "DEMO_VIEWER", "branch_id": ch_branch["id"]},
    ]

    creds = {"environment": "demo-preview", "base_url": BASE_URL, "accounts": {}}
    for acc in qa_accounts:
        pw = secrets.token_urlsafe(12) + "!A1"
        payload = {
            "email": acc["email"],
            "password": pw,
            "full_name": acc["full_name"],
            "role_names": [acc["role"]],
            "branch_id": acc["branch_id"],
        }
        st, res = req("POST", "/auth/users", token=founder_token, data=payload)
        if st in (200, 201):
            l_st, l_res = req("POST", "/auth/login", data={"email": acc["email"], "password": pw})
            creds["accounts"][acc["key"]] = {
                "email": acc["email"],
                "password": pw,
                "role": acc["role"],
                "branch_id": acc["branch_id"],
                "user_id": res.get("id"),
                "login_verified": l_st == 200,
            }
            print(f"[CREATED+VERIFIED={l_st==200}] {acc['role']}: {acc['email']}")
        else:
            print(f"[STATUS {st}] {acc['role']} ({acc['email']}): {res}")

    os.makedirs("qa", exist_ok=True)
    with open("qa/.qa_credentials.json", "w", encoding="utf-8") as f:
        json.dump(creds, f, indent=2)
    print(f"Saved {len(creds['accounts'])} verified accounts to qa/.qa_credentials.json")

if __name__ == "__main__":
    main()
