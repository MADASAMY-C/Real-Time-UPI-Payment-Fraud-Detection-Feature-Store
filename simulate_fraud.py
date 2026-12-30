import time, urllib.request, json

BASE = "http://localhost:8000"

def req(path, payload=None):
    data = json.dumps(payload).encode() if payload else None
    headers = {"Content-Type": "application/json"} if payload else {}
    r = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read().decode())

print("1. Normal UPI baseline check (User 101):")
print(req("/predict/101"))

print("\n2. Simulating sudden velocity & failed PIN attack on User 101...")
for i in range(1, 4):
    res = req("/ingest", {"user_id": 101, "avg_spend_30d": 480.0, "tx_count_1h": i * 5, "failed_attempts_1h": i * 2})
    score = req("/predict/101")
    print(f"Burst #{i} -> is_fraud={score['is_fraud']} | features={score['features']} | lookup={score['latency_ms']}ms")
    time.sleep(0.3)