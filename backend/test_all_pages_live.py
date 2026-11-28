import httpx
import json
import sys

BASE_API = "http://127.0.0.1:8000"
BASE_FRONTEND = "http://127.0.0.1:5173"

def run_tests():
    print("=== LIVE HUMEEN OS COMPREHENSIVE VERIFICATION ===")
    
    with httpx.Client(timeout=10.0) as client:
        # 1. Test Login
        print("\n--- Testing Backend Authentication ---")
        login_resp = client.post(f"{BASE_API}/api/v1/auth/login", json={"email": "founder@humeen.com", "password": "founder12345"})
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"Login OK: Received JWT Token (Length {len(token)})")

        # 2. Test Core Backend Endpoints
        print("\n--- Testing Backend Modules & Endpoints ---")
        endpoints = [
            ("GET", "/health"),
            ("GET", "/api/v1/ai/health"),
            ("GET", "/api/v1/ai/infrastructure"),
            ("GET", "/api/v1/ai/admin/config"),
            ("GET", "/api/v1/ai/lead-automation/leads"),
            ("GET", "/api/v1/crm/leads"),
            ("GET", "/api/v1/projects"),
            ("GET", "/api/v1/leaves/applications"),
            ("GET", "/api/v1/ai/workflows"),
            ("GET", "/api/v1/ai/scheduled-jobs"),
        ]
        for method, ep in endpoints:
            resp = client.request(method, f"{BASE_API}{ep}", headers=headers)
            print(f"API {method} {ep}: HTTP {resp.status_code}")
            assert resp.status_code == 200, f"Endpoint {ep} failed with status {resp.status_code}"

        # 3. Test Lead Automation Script Generation & Calling Compliance
        print("\n--- Testing Lead Outreach Generation & Compliance ---")
        script_resp = client.post(
            f"{BASE_API}/api/v1/ai/lead-automation/generate-script",
            headers=headers,
            json={
                "lead_name": "Murugan",
                "company_name": "Kovai Precision Tex Machineries",
                "industry": "Textiles",
                "website_status": "Offline website, no mobile responsiveness",
                "language": "Tamil",
            }
        )
        assert script_resp.status_code == 200
        print(f"Outreach Script Generated: {script_resp.json()['status']} (Language: {script_resp.json()['language']})")

        call_resp = client.post(
            f"{BASE_API}/api/v1/ai/lead-automation/call-preview",
            headers=headers,
            json={
                "lead_id": "lead-chn-01",
                "phone_number": "+91 98421 88721",
                "lead_name": "Murugan",
                "company_name": "Kovai Precision Tex Machineries",
                "call_hour_ist": 14,
            }
        )
        assert call_resp.status_code == 200
        print(f"Calling Compliance Check: {call_resp.json()['simulation_status']}, TRAI Window: {call_resp.json()['compliance']['calling_window_ist']}")

        # 4. Test Frontend Routes
        print("\n--- Testing Frontend Routes on Vite (127.0.0.1:5173) ---")
        frontend_routes = [
            "/",
            "/login",
            "/companies",
            "/finance",
            "/payroll",
            "/procurement",
            "/assets",
            "/portal",
            "/communication",
            "/calendar",
            "/support",
            "/it",
            "/documents",
            "/analytics",
            "/employees",
            "/recruitment",
            "/attendance",
            "/leaves",
            "/performance",
            "/crm",
            "/crm/leads",
            "/crm/pipeline",
            "/crm/clients",
            "/projects",
            "/work-reports",
            "/automation",
            "/founder",
            "/founder/ai-config",
            "/founder/lead-automation",
            "/founder/workflows",
            "/founder/operations",
            "/founder/schedules",
            "/founder/agents",
            "/founder/chat",
            "/founder/approvals",
            "/founder/usage",
            "/founder/executions",
            "/founder/health",
            "/founder/voice",
        ]

        for route in frontend_routes:
            f_resp = client.get(f"{BASE_FRONTEND}{route}")
            assert f_resp.status_code == 200, f"Route {route} failed with status {f_resp.status_code}"
            assert '<div id="root"></div>' in f_resp.text, f"Route {route} missing #root mounting container"
            print(f"Frontend Route {route.ljust(26)}: HTTP {f_resp.status_code} OK (HTML Length: {len(f_resp.text)})")

        print(f"\nSUCCESS: All {len(frontend_routes)} Frontend Routes and {len(endpoints) + 2} Backend Endpoints Verified LIVE!")

if __name__ == "__main__":
    run_tests()
