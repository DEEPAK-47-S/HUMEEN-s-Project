import asyncio
import time
import httpx
import json
import os
import pymysql
import math

BASE_URL = "http://127.0.0.1:8000"
TOTAL_USERS = 100
TOTAL_REQUESTS = 1000
REQUESTS_PER_USER = TOTAL_REQUESTS // TOTAL_USERS  # 10 requests per user

def percentile(data, p):
    if not data:
        return 0.0
    sorted_data = sorted(data)
    k = (len(sorted_data) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_data[int(k)]
    d0 = sorted_data[int(f)] * (c - k)
    d1 = sorted_data[int(c)] * (k - f)
    return d0 + d1

ENDPOINTS = [
    "/api/v1/auth/me",
    "/api/v1/ai/agents",
    "/api/v1/dashboard/overview",
    "/api/v1/ai/command-center/metrics",
    "/api/v1/finance/summary",
]

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

async def login(client: httpx.AsyncClient):
    resp = await client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"email": "founder@humeen.ai", "password": "Password123!"},
        timeout=15.0
    )
    if resp.status_code == 200:
        return resp.json().get("access_token")
    return None

async def worker(user_id: int, token: str, latencies: list, status_codes: list, active_counter: list, max_in_flight: list):
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        for req_idx in range(REQUESTS_PER_USER):
            endpoint = ENDPOINTS[(user_id + req_idx) % len(ENDPOINTS)]
            active_counter[0] += 1
            if active_counter[0] > max_in_flight[0]:
                max_in_flight[0] = active_counter[0]
            
            t0 = time.perf_counter()
            try:
                r = await client.get(f"{BASE_URL}{endpoint}", headers=headers)
                dur = (time.perf_counter() - t0) * 1000.0  # ms
                latencies.append(dur)
                status_codes.append(r.status_code)
            except Exception as e:
                dur = (time.perf_counter() - t0) * 1000.0
                latencies.append(dur)
                status_codes.append(500)
            finally:
                active_counter[0] -= 1

def get_mysql_stats():
    conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_prod')
    stats = {}
    with conn.cursor() as cur:
        cur.execute("SHOW STATUS LIKE 'Threads_connected';")
        stats['threads_connected'] = int(cur.fetchone()[1])
        cur.execute("SHOW STATUS LIKE 'Max_used_connections';")
        stats['max_used_connections'] = int(cur.fetchone()[1])
        cur.execute("SHOW STATUS LIKE 'Slow_queries';")
        stats['slow_queries'] = int(cur.fetchone()[1])
        cur.execute("SHOW STATUS LIKE 'Innodb_row_lock_waits';")
        stats['innodb_row_lock_waits'] = int(cur.fetchone()[1])
        cur.execute("SHOW STATUS LIKE 'Innodb_row_lock_time_avg';")
        stats['innodb_row_lock_time_avg_ms'] = float(cur.fetchone()[1])
    conn.close()
    return stats

async def run_benchmark():
    print(f"[*] Starting 100 Concurrent Users Load Test against MySQL 8.4 (Port 3307)...")
    initial_mysql_stats = get_mysql_stats()
    print(f"[*] Initial MySQL Status: {initial_mysql_stats}")

    # Step 1: Pre-authenticate
    async with httpx.AsyncClient(timeout=15.0) as auth_client:
        token = await login(auth_client)
        assert token, "Failed to login as founder@humeen.ai"

    latencies = []
    status_codes = []
    active_counter = [0]
    max_in_flight = [0]

    # Step 2: Spawn 100 simultaneous workers
    t_start = time.perf_counter()
    tasks = [
        worker(uid, token, latencies, status_codes, active_counter, max_in_flight)
        for uid in range(TOTAL_USERS)
    ]
    await asyncio.gather(*tasks)
    total_duration = time.perf_counter() - t_start

    final_mysql_stats = get_mysql_stats()

    # Calculations
    p50 = float(percentile(latencies, 50))
    p90 = float(percentile(latencies, 90))
    p95 = float(percentile(latencies, 95))
    p99 = float(percentile(latencies, 99))
    avg_lat = float(sum(latencies) / len(latencies)) if latencies else 0.0
    min_lat = float(min(latencies)) if latencies else 0.0
    max_lat = float(max(latencies)) if latencies else 0.0
    throughput = len(latencies) / total_duration
    success_count = sum(1 for c in status_codes if c == 200)
    error_count = len(status_codes) - success_count

    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "database_engine": "MySQL 8.4 LTS (InnoDB, port 3307)",
        "database_name": "humeen_prod",
        "total_virtual_users": TOTAL_USERS,
        "max_concurrent_in_flight_observed": max_in_flight[0],
        "total_requests": len(latencies),
        "successful_requests_200": success_count,
        "failed_requests": error_count,
        "error_rate_pct": (error_count / len(latencies)) * 100.0,
        "total_test_duration_sec": round(total_duration, 2),
        "throughput_req_per_sec": round(throughput, 2),
        "latency_metrics_ms": {
            "min": round(min_lat, 2),
            "p50": round(p50, 2),
            "p90": round(p90, 2),
            "p95": round(p95, 2),
            "p99": round(p99, 2),
            "max": round(max_lat, 2),
            "mean": round(avg_lat, 2)
        },
        "mysql_84_telemetry": {
            "max_used_connections": final_mysql_stats['max_used_connections'],
            "threads_connected": final_mysql_stats['threads_connected'],
            "slow_queries_count": final_mysql_stats['slow_queries'],
            "innodb_row_lock_waits": final_mysql_stats['innodb_row_lock_waits'],
            "innodb_row_lock_time_avg_ms": final_mysql_stats['innodb_row_lock_time_avg_ms']
        }
    }

    os.makedirs("docs", exist_ok=True)
    report_path = "docs/HUMEEN_OS_MYSQL_100_USER_PERFORMANCE_BENCHMARK.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n" + "="*60)
    print("=== MYSQL 8.4 100 CONCURRENT USERS BENCHMARK RESULTS ===")
    print("="*60)
    print(f"Total Requests:      {len(latencies)} (Success: {success_count}, Failed: {error_count})")
    print(f"Max In-Flight:       {max_in_flight[0]} simultaneous workers")
    print(f"Duration:            {total_duration:.2f} s")
    print(f"Throughput:          {throughput:.2f} req/s")
    print(f"p50 Latency:         {p50:.2f} ms")
    print(f"p95 Latency:         {p95:.2f} ms")
    print(f"p99 Latency:         {p99:.2f} ms")
    print(f"Average Latency:     {avg_lat:.2f} ms")
    print(f"MySQL Max Conns:     {final_mysql_stats['max_used_connections']}")
    print(f"InnoDB Lock Waits:   {final_mysql_stats['innodb_row_lock_waits']}")
    print(f"Slow Queries:        {final_mysql_stats['slow_queries']}")
    print("="*60)

if __name__ == "__main__":
    asyncio.run(run_benchmark())
