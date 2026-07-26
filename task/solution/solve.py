import os
import glob
import gzip
import json
import math
import hashlib
from datetime import datetime, timezone

def is_valid_hex(s: str) -> bool:
    if not isinstance(s, str):
        return False
    try:
        bytes.fromhex(s)
        return True
    except ValueError:
        return False

def calc_sha256(service: str, trace_id: str, payload_hex: str) -> str:
    data = f"{service}:{trace_id}:{payload_hex}".encode("utf-8")
    return hashlib.sha256(data).hexdigest()

def get_5min_window(dt: datetime) -> str:
    minute_floored = dt.minute - (dt.minute % 5)
    window_dt = dt.replace(minute=minute_floored, second=0, microsecond=0)
    return window_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

def main():
    os.makedirs("/app/output", exist_ok=True)
    
    log_files = glob.glob("/app/data/logs/*.json.gz")
    
    corrupted_counts = {}
    valid_records = []
    
    for filepath in log_files:
        with gzip.open(filepath, "rt", encoding="utf-8") as f:
            records = json.load(f)
            for rec in records:
                service = rec.get("service_name", "unknown")
                trace_id = rec.get("trace_id", "")
                payload_hex = rec.get("payload_hex", "")
                checksum = rec.get("checksum", "")
                
                # Integrity verification
                if not is_valid_hex(payload_hex) or calc_sha256(service, trace_id, payload_hex) != checksum:
                    corrupted_counts[service] = corrupted_counts.get(service, 0) + 1
                    continue
                
                valid_records.append(rec)
    
    # Write rejected report CSV
    rejected_rows = ["service_name,corrupted_count"]
    for svc in sorted(corrupted_counts.keys()):
        rejected_rows.append(f"{svc},{corrupted_counts[svc]}")
    
    with open("/app/output/rejected_report.csv", "w", encoding="utf-8") as f:
        f.write("\n".join(rejected_rows) + "\n")
    
    # Deduplication by (trace_id, timestamp), keeping minimum latency_ms
    dedup_map = {}
    for rec in valid_records:
        key = (rec["trace_id"], rec["timestamp"])
        if key not in dedup_map or rec["latency_ms"] < dedup_map[key]["latency_ms"]:
            dedup_map[key] = rec
            
    deduped_records = list(dedup_map.values())
    
    # Grouping by 5-minute windows
    windows_map = {}
    for rec in deduped_records:
        dt = datetime.fromisoformat(rec["timestamp"].replace("Z", "+00:00"))
        w_start = get_5min_window(dt)
        if w_start not in windows_map:
            windows_map[w_start] = []
        windows_map[w_start].append(rec)
        
    metrics_summary = []
    for w_start in sorted(windows_map.keys()):
        recs = windows_map[w_start]
        total_valid = len(recs)
        
        # Calculate p95 latency
        latencies = sorted(r["latency_ms"] for r in recs)
        # Nearest rank formula: ceil(0.95 * N) - 1
        p95_idx = max(0, math.ceil(0.95 * total_valid) - 1)
        p95_val = round(float(latencies[p95_idx]), 2)
        
        # Overall error rate
        errors = sum(1 for r in recs if r["status_code"] >= 500)
        error_rate = round(errors / total_valid, 4)
        
        # Anomalous services (service-specific error rate > 0.15)
        svc_total = {}
        svc_errors = {}
        for r in recs:
            s = r["service_name"]
            svc_total[s] = svc_total.get(s, 0) + 1
            if r["status_code"] >= 500:
                svc_errors[s] = svc_errors.get(s, 0) + 1
                
        anomalous = []
        for s, total in svc_total.items():
            err_count = svc_errors.get(s, 0)
            if (err_count / total) > 0.15:
                anomalous.append(s)
                
        anomalous_sorted = sorted(anomalous)
        
        metrics_summary.append({
            "window_start": w_start,
            "total_valid_logs": total_valid,
            "p95_latency_ms": p95_val,
            "error_rate": error_rate,
            "anomalous_services": anomalous_sorted
        })
        
    with open("/app/output/metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, indent=2)

if __name__ == "__main__":
    main()
