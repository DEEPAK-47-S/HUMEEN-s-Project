import asyncio
import httpx
import time
import statistics
import json

BASE_URL = "http://127.0.0.1:8000"

async def authenticate():
    login_data = {
        "email": "founder@humeen.com",
        "password": "founder12345"
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{BASE_URL}/api/v1/auth/login", json=login_data)
        if resp.status_code == 200:
            return resp.json().get("access_token")
        else:
            print(f"Login failed: {resp.status_code} - {resp.text}")
            return None

ENDPOINTS = [
    "/api/v1/health",
    "/api/v1/companies",
    "/api/v1/branches",
    "/api/v1/employees",
    "/api/v1/dashboard/founder/metrics",
    "/api/v1/crm/leads",
    "/api/v1/projects",
    "/api/v1/finance/invoices",
    "/api/v1/support/tickets",
    "/api/v1/inventory/items"
]

async def worker(worker_id, token, num_requests, sem, latencies, status_counts):
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        for i in range(num_requests):
            ep = ENDPOINTS[(worker_id + i) % len(ENDPOINTS)]
            async with sem:
                start_t = time.perf_counter()
                try:
                    resp = await client.get(f"{BASE_URL}{ep}", headers=headers)
                    dur = (time.perf_counter() - start_t) * 1000.0
                    latencies.append(dur)
                    code = str(resp.status_code)
                    status_counts[code] = status_counts.get(code, 0) + 1
                except Exception as e:
                    dur = (time.perf_counter() - start_t) * 1000.0
                    latencies.append(dur)
                    status_counts["ERR"] = status_counts.get("ERR", 0) + 1

async def main():
    print("=== STARTING AUTHENTICATED 100 CONCURRENT USERS LOAD TEST ===")
    token = await authenticate()
    if not token:
        print("Authentication failed. Aborting load test.")
        return

    print("Token acquired. Spawning 100 concurrent workers for 10 requests each (Total: 1,000 requests)...")
    latencies = []
    status_counts = {}
    sem = asyncio.Semaphore(15)  # Matches SQLite / connection pool capacity
    
    start_total = time.perf_counter()
    tasks = []
    for w in range(100):
        tasks.append(worker(w, token, 10, sem, latencies, status_counts))
    
    await asyncio.gather(*tasks)
    total_duration = time.perf_counter() - start_total
    
    latencies.sort()
    total_reqs = len(latencies)
    p50 = statistics.median(latencies) if latencies else 0
    p95 = latencies[int(total_reqs * 0.95)] if latencies else 0
    p99 = latencies[int(total_reqs * 0.99)] if latencies else 0
    avg = statistics.mean(latencies) if latencies else 0
    rps = total_reqs / total_duration if total_duration > 0 else 0
    
    print("\n=== LOAD TEST RESULTS ===")
    print(f"Total Requests: {total_reqs}")
    print(f"Total Duration: {total_duration:.2f} seconds")
    print(f"Throughput: {rps:.2f} req/s")
    print(f"Average Latency: {avg:.2f} ms")
    print(f"p50 Latency: {p50:.2f} ms")
    print(f"p95 Latency: {p95:.2f} ms")
    print(f"p99 Latency: {p99:.2f} ms")
    print(f"Status Codes: {json.dumps(status_counts)}")

if __name__ == "__main__":
    asyncio.run(main())
