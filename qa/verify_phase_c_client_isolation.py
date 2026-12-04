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

    # 1. Check /crm/clients
    st_c, clients = req("GET", "/crm/clients", token=founder_tok)
    print(f"GET /crm/clients -> {st_c}, count={len(clients) if isinstance(clients, list) else clients}")
    ca_rec = next((c for c in (clients or []) if c.get("email") == "qa.client.a@example.com"), None)
    cb_rec = next((c for c in (clients or []) if c.get("email") == "qa.client.b@example.com"), None)
    print("Client A record:", bool(ca_rec), ca_rec.get("id") if ca_rec else None)
    print("Client B record:", bool(cb_rec), cb_rec.get("id") if cb_rec else None)

    # 2. Check /projects for Client A and Client B
    st_pa, pa = req("GET", "/projects", token=ca_tok)
    st_pb, pb = req("GET", "/projects", token=cb_tok)
    print(f"Client A GET /projects -> {st_pa} (count={len(pa) if isinstance(pa, list) else pa})")
    print(f"Client B GET /projects -> {st_pb} (count={len(pb) if isinstance(pb, list) else pb})")

    # 3. Check /finance/invoices for Client A and Client B
    st_ia, ia = req("GET", "/finance/invoices", token=ca_tok)
    st_ib, ib = req("GET", "/finance/invoices", token=cb_tok)
    print(f"Client A GET /finance/invoices -> {st_ia}")
    print(f"Client B GET /finance/invoices -> {st_ib}")

    # 4. Check /support/tickets for Client A and Client B
    st_ta, ta = req("GET", "/support/tickets", token=ca_tok)
    st_tb, tb = req("GET", "/support/tickets", token=cb_tok)
    print(f"Client A GET /support/tickets -> {st_ta} (count={len(ta) if isinstance(ta, list) else ta})")
    print(f"Client B GET /support/tickets -> {st_tb} (count={len(tb) if isinstance(tb, list) else tb})")

if __name__ == "__main__":
    main()
