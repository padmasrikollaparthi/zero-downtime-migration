from flask import Flask, jsonify, request
import requests
import time
import json
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

LEGACY_URL = "http://legacy_service:8081/legacy/orders"
MICRO_URL = "http://micro_service:8082/micro/orders"

OUTPUT_DIR = "/app/output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

config = {
    "micro_pct": 0
}

metrics = {
    "legacy_request_count": 0,
    "micro_request_count": 0,
    "legacy_error_count": 0,
    "micro_error_count": 0,
    "consistent_writes": 0,
    "inconsistent_writes": 0,
    "legacy_latencies": [],
    "micro_latencies": []
}

executor = ThreadPoolExecutor(max_workers=2)


def send_request(url, data):
    start = time.time()
    try:
        r = requests.post(url, json=data, timeout=0.5)
        latency = (time.time() - start) * 1000
        return r, latency
    except Exception:
        latency = (time.time() - start) * 1000
        return None, latency


@app.route("/config", methods=["POST"])
def update_config():
    data = request.json
    config["micro_pct"] = int(data.get("micro_pct", 0))

    return jsonify({
        "micro_pct": config["micro_pct"],
        "updated": True
    })


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.json

    customer_id = data["customer_id"]
    micro_pct = config["micro_pct"]

    routed_to = "micro" if (customer_id % 100) < micro_pct else "legacy"

    f1 = executor.submit(send_request, LEGACY_URL, data)
    f2 = executor.submit(send_request, MICRO_URL, data)

    legacy_resp, legacy_latency = f1.result()
    micro_resp, micro_latency = f2.result()

    legacy_id = None
    micro_id = None

    legacy_success = legacy_resp and legacy_resp.status_code < 300
    micro_success = micro_resp and micro_resp.status_code < 300

    if legacy_success:
        legacy_id = legacy_resp.json().get("order_id")
        metrics["legacy_latencies"].append(legacy_latency)
    else:
        metrics["legacy_error_count"] += 1

    if micro_success:
        micro_id = micro_resp.json().get("order_id")
        metrics["micro_latencies"].append(micro_latency)
    else:
        metrics["micro_error_count"] += 1

    if routed_to == "legacy":
        metrics["legacy_request_count"] += 1
    else:
        metrics["micro_request_count"] += 1

    if legacy_success and micro_success:
        metrics["consistent_writes"] += 1
        consistent = True
    else:
        metrics["inconsistent_writes"] += 1
        consistent = False

    return jsonify({
        "routed_to": routed_to,
        "legacy_order_id": legacy_id,
        "micro_order_id": micro_id,
        "consistent": consistent,
        "latency_ms": {
            "legacy": legacy_latency,
            "micro": micro_latency
        }
    })


def percentile(data, p):
    if not data:
        return 0
    data = sorted(data)
    index = int(len(data) * p) - 1
    index = max(0, min(index, len(data) - 1))
    return data[index]


@app.route("/metrics")
def get_metrics():

    legacy_count = metrics["legacy_request_count"]
    micro_count = metrics["micro_request_count"]

    consistent = metrics["consistent_writes"]
    inconsistent = metrics["inconsistent_writes"]

    total = consistent + inconsistent
    rate = (consistent / total * 100) if total > 0 else 0

    response = {
        "micro_pct": config["micro_pct"],
        "legacy_request_count": legacy_count,
        "micro_request_count": micro_count,
        "legacy_error_count": metrics["legacy_error_count"],
        "micro_error_count": metrics["micro_error_count"],
        "consistent_writes": consistent,
        "inconsistent_writes": inconsistent,
        "consistency_rate_pct": rate,
        "legacy_p99_ms": percentile(metrics["legacy_latencies"], 0.99),
        "micro_p99_ms": percentile(metrics["micro_latencies"], 0.99)
    }

    with open(f"{OUTPUT_DIR}/metrics_snapshot.json", "w") as f:
        json.dump(response, f)

    return jsonify(response)


@app.route("/rollback", methods=["POST"])
def rollback():

    previous_pct = config["micro_pct"]
    config["micro_pct"] = 0

    log_entry = {
        "rollback_triggered_at": datetime.utcnow().isoformat(),
        "micro_pct_before": previous_pct
    }

    with open(f"{OUTPUT_DIR}/rollback_log.jsonl", "a") as f:
        f.write(json.dumps(log_entry) + "\n")

    return jsonify({
        "rolled_back": True,
        "micro_pct": 0
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
