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
    ca_tok = login("client_a")
    cb_tok = login("client_b")

    # 1. Verify unlinked projects = 0
    st_pa0, pa0 = req("GET", "/projects", token=ca_tok)
    st_pb0, pb0 = req("GET", "/projects", token=cb_tok)
    print(f"Unlinked Client A /projects: {st_pa0}, count={len(pa0) if isinstance(pa0, list) else pa0}")
    print(f"Unlinked Client B /projects: {st_pb0}, count={len(pb0) if isinstance(pb0, list) else pb0}")

    # 2. Ensure Client A & Client B exist in /crm/clients
    _, clients = req("GET", "/crm/clients", token=founder_tok)
    ca_rec = next((c for c in clients if c.get("email") == "qa.client.a@example.com"), None)
    cb_rec = next((c for c in clients if c.get("email") == "qa.client.b@example.com"), None)
    if not ca_rec:
        st, ca_rec = req("POST", "/crm/clients", token=founder_tok, data={"name": "QA Client A Corp", "email": "qa.client.a@example.com", "industry": "Technology"})
        print("Created Client A:", st, ca_rec.get("id") if isinstance(ca_rec, dict) else ca_rec)
    if not cb_rec:
        st, cb_rec = req("POST", "/crm/clients", token=founder_tok, data={"name": "QA Client B Corp", "email": "qa.client.b@example.com", "industry": "Finance"})
        print("Created Client B:", st, cb_rec.get("id") if isinstance(cb_rec, dict) else cb_rec)

    # 3. Ensure 1 project per client
    _, all_projs = req("GET", "/projects", token=founder_tok)
    pa_proj = next((p for p in all_projs if p.get("name") == "QA-CLIENT-A-PROJECT"), None)
    pb_proj = next((p for p in all_projs if p.get("name") == "QA-CLIENT-B-PROJECT"), None)
    if not pa_proj and isinstance(ca_rec, dict) and ca_rec.get("id"):
        st, pa_proj = req("POST", "/projects", token=founder_tok, data={"name": "QA-CLIENT-A-PROJECT", "client_id": ca_rec["id"], "status": "Active"})
        print("Created Project A:", st, pa_proj.get("id") if isinstance(pa_proj, dict) else pa_proj)
    if not pb_proj and isinstance(cb_rec, dict) and cb_rec.get("id"):
        st, pb_proj = req("POST", "/projects", token=founder_tok, data={"name": "QA-CLIENT-B-PROJECT", "client_id": cb_rec["id"], "status": "Active"})
        print("Created Project B:", st, pb_proj.get("id") if isinstance(pb_proj, dict) else pb_proj)

    # 4. Verify Client A sees ONLY Project A, Client B sees ONLY Project B
    _, ca_list = req("GET", "/projects", token=ca_tok)
    _, cb_list = req("GET", "/projects", token=cb_tok)
    print("Client A /projects names:", [p.get("name") for p in ca_list] if isinstance(ca_list, list) else ca_list)
    print("Client B /projects names:", [p.get("name") for p in cb_list] if isinstance(cb_list, list) else cb_list)

    # 5. Cross-client detail IDOR
    if pb_proj and isinstance(pb_proj, dict) and pb_proj.get("id"):
        st_idor_a, _ = req("GET", f"/projects/{pb_proj['id']}", token=ca_tok)
        print(f"Client A -> Client B project detail: {st_idor_a} (expected 403)")
    if pa_proj and isinstance(pa_proj, dict) and pa_proj.get("id"):
        st_idor_b, _ = req("GET", f"/projects/{pa_proj['id']}", token=cb_tok)
        print(f"Client B -> Client A project detail: {st_idor_b} (expected 403)")

if __name__ == "__main__":
    main()
