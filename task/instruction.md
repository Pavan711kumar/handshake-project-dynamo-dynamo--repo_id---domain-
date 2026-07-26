Process raw microservice log stream archives located in `/app/data/logs/*.json.gz` and generate verified summary metrics and rejection reports.

1. Parse all compressed JSON log files under `/app/data/logs/`. Each record is a JSON object containing `service_name` (string), `trace_id` (string), `timestamp` (ISO 8601 string, e.g. `2026-07-26T10:00:15Z`), `latency_ms` (integer), `status_code` (integer), `payload_hex` (string), and `checksum` (string).

2. Perform record integrity validation:
   - Validate that `payload_hex` is a valid hexadecimal string.
   - Verify SHA-256 integrity by computing SHA-256 of `f"{service_name}:{trace_id}:{payload_hex}"` (UTF-8 encoded).
   - If `payload_hex` is invalid hex or the calculated SHA-256 string does not match `checksum`, flag the record as corrupted and exclude it from metrics calculations.

3. Write a summary CSV file of corrupted records to `/app/output/rejected_report.csv` with headers `service_name,corrupted_count`. Count all rejected records per service and output rows sorted alphabetically by `service_name`.

4. Deduplicate remaining valid records by `(trace_id, timestamp)`. If duplicate records share the exact same `trace_id` and `timestamp`, keep only the record with the minimum `latency_ms`.

5. Group deduplicated valid records into fixed 5-minute time windows starting from the earliest valid timestamp rounded down to 5-minute alignment (e.g. `10:00:00Z`, `10:05:00Z`).

6. For each 5-minute window, calculate:
   - `window_start`: ISO 8601 timestamp formatted as `YYYY-MM-DDTHH:MM:SSZ` (e.g. `2026-07-26T10:00:00Z`).
   - `total_valid_logs`: Integer count of deduplicated valid records in this window.
   - `p95_latency_ms`: 95th percentile latency using nearest-rank index `ceil(0.95 * total_valid_logs) - 1` over ascending sorted latencies, rounded to 2 decimal places.
   - `error_rate`: Ratio of logs with `status_code >= 500` divided by `total_valid_logs`, rounded to 4 decimal places.
   - `anomalous_services`: Array of unique `service_name` strings where the error rate for that specific service within the window exceeds 0.15 (15%), sorted alphabetically.

7. Write the array of 5-minute window metric objects to `/app/output/metrics_summary.json` formatted with 2 spaces indentation, ordered chronologically by `window_start`.

You have 300 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
