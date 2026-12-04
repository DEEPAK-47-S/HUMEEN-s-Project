import json
import urllib.request
import urllib.error

BASE = "https://fastapi-backend-production-d56af28a.up.railway.app/api/v1"
creds = json.load(open("qa/.qa_credentials.json"))["accounts"]

def req(m, p, t=None, d=None):
    r = urllib.request.Request(
        BASE + p,
        data=json.dumps(d).encode() if d else None,
        headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + t} if t else {})},
        method=m,
    )
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code

endpoints = [
    ("GET", "/dashboard/founder-analytics?period=monthly", None),
    ("GET", "/employees", None),
    ("GET", "/crm/leads", None),
    ("GET", "/finance/invoices", None),
    ("GET", "/projects", None),
    ("GET", "/support/tickets", None),
    ("POST", "/auth/data-feed/preview", {"employee_count": 100, "months": 12}),
    ("POST", "/crm/leads", {"company_name": "DemoViewerBlockTest"}),
]

for key, acc in creds.items():
    r = urllib.request.Request(
        BASE + "/auth/login",
        data=json.dumps({"email": acc["email"], "password": acc["password"]}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(r, timeout=20) as resp:
        tok = json.loads(resp.read())["access_token"]
    row = [f"{acc['role']:15}"]
    for m, p, d in endpoints:
        if p == "/crm/leads" and m == "POST" and key != "demo_viewer":
            row.append("SKIP")
            continue
        st = req(m, p, tok, d)
        row.append(f"{st}")
    print(" | ".join(row))
