import os
import json
import csv
from pathlib import Path

def test_metrics_summary_file_exists():
    """/app/output/metrics_summary.json must exist."""
    assert Path("/app/output/metrics_summary.json").exists(), "metrics_summary.json is missing"

def test_rejected_report_file_exists():
    """/app/output/rejected_report.csv must exist."""
    assert Path("/app/output/rejected_report.csv").exists(), "rejected_report.csv is missing"

def test_rejected_report_schema_and_counts():
    """rejected_report.csv contains valid headers and accurate corrupted counts per service sorted alphabetically."""
    with open("/app/output/rejected_report.csv", "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        
    assert len(rows) >= 2, "rejected_report.csv is empty or missing data"
    assert rows[0] == ["service_name", "corrupted_count"], f"Invalid headers: {rows[0]}"
    
    # Check alphabetical ordering
    services = [r[0] for r in rows[1:]]
    assert services == sorted(services), "Services in rejected_report.csv are not sorted alphabetically"
    
    # Verify expected corrupted count for auth-service (1) and user-service (1)
    counts = dict(rows[1:])
    assert counts.get("auth-service") == "1", f"Expected auth-service count 1, got {counts.get('auth-service')}"
    assert counts.get("user-service") == "1", f"Expected user-service count 1, got {counts.get('user-service')}"

def test_metrics_summary_structure_and_values():
    """metrics_summary.json contains 5-minute windows sorted chronologically with correct metrics."""
    with open("/app/output/metrics_summary.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        
    assert isinstance(data, list), "metrics_summary.json must contain a JSON array"
    assert len(data) == 2, f"Expected 2 windows, got {len(data)}"
    
    required_keys = {"window_start", "total_valid_logs", "p95_latency_ms", "error_rate", "anomalous_services"}
    
    # Check window 1 (10:00:00Z)
    w1 = data[0]
    assert required_keys <= w1.keys(), f"Missing required keys in window 1: {w1}"
    assert w1["window_start"] == "2026-07-26T10:00:00Z"
    assert w1["total_valid_logs"] == 3
    assert w1["p95_latency_ms"] == 300.0
    assert w1["error_rate"] == 0.3333
    assert w1["anomalous_services"] == ["auth-service"]
    
    # Check window 2 (10:05:00Z)
    w2 = data[1]
    assert required_keys <= w2.keys(), f"Missing required keys in window 2: {w2}"
    assert w2["window_start"] == "2026-07-26T10:05:00Z"
    assert w2["total_valid_logs"] == 3
    assert w2["p95_latency_ms"] == 200.0
    assert w2["error_rate"] == 0.6667
    assert w2["anomalous_services"] == ["auth-service"]
