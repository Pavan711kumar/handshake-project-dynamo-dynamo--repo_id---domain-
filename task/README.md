# Dynamo Task: Log Anomaly Windowing Engine (`dynamo/log-anomaly-windowing`)

## Overview
This task requires an agent to process compressed microservice log streams (`/app/data/logs/*.json.gz`), perform integrity checks, filter out corrupted records, deduplicate valid trace logs, and produce aggregated 5-minute metric windows and rejection reports.

## Taxonomy
- **Category**: `software_engineering`
- **Subcategory**: `feature_implementation`
- **Task Objective**: `["implement", "transform"]`
- **Artifact Type**: `["codebase", "dataset_or_tabular_file"]`

## Expected Outputs
1. `/app/output/metrics_summary.json` - JSON array of 5-minute metric summary objects (chronologically ordered).
2. `/app/output/rejected_report.csv` - CSV report of corrupted record counts per service (alphabetically ordered).

## Solution Strategy
The reference solution (`solution/solve.py`) decompresses all gzip archives, validates hex payload formatting and SHA-256 checksums, tracks rejected log counts per service, deduplicates records by `(trace_id, timestamp)` selecting minimum latency, groups records into 5-minute ISO 8601 windows, computes p95 latency and service error rates, and writes formatted output files.

## Verification
`tests/test_outputs.py` executes pytest assertions against `/app/output/metrics_summary.json` and `/app/output/rejected_report.csv` to verify existence, schema, sorting, and arithmetic accuracy.
