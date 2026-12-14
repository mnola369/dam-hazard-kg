import csv
import os
import platform
import statistics
import sys
import time

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5001"
REPEATS = int(sys.argv[2]) if len(sys.argv) > 2 else 5

REQUESTS = [
    ("q1 high hazard dams, many flash floods", "/api/questions/q1"),
    ("q2 inspected before a flood declaration", "/api/questions/q2"),
    ("q3 condition and flood events", "/api/questions/q3"),
    ("q4 no emergency plan, dam failure", "/api/questions/q4"),
    ("q5 counties to prioritise", "/api/questions/q5"),
    ("q6 hazard types in counties with dams", "/api/questions/q6"),
    ("filter: no filter (first 200 dams)", "/api/dams"),
    ("filter: Arizona", "/api/dams?state=04"),
    ("filter: high hazard, no emergency plan", "/api/dams?hazard_potential=high&eap=no"),
    ("filter: Texas, high hazard, poor condition", "/api/dams?state=48&hazard_potential=high&condition=poor"),
    ("filter: Oklahoma, flood and flash flood since 2015", "/api/dams?state=40&hazard=flood,flashFlood&since=2015"),
]
EXTRA = [
    ("county panel (Muskogee, OK)", "/api/county/40101"),
    ("CSV export (Arizona)", "/api/dams.csv?state=04"),
    ("meta (filter values and counts)", "/api/meta"),
]

def machine():
    return (f"{platform.platform()}, {platform.processor() or platform.machine()}, "
            f"{os.cpu_count()} cores, Python {platform.python_version()}")

def once(path):
    t = time.perf_counter()
    r = requests.get(BASE + path, timeout=600)
    ms = (time.perf_counter() - t) * 1000
    rows = None
    if r.headers.get("Content-Type", "").startswith("application/json"):
        body = r.json()
        rows = len(body["rows"]) if isinstance(body, dict) and "rows" in body else None
    elif ".csv" in path:
        rows = max(r.text.count("\n") - 1, 0)
    return r.status_code, ms, rows, len(r.content)

def main():
    os.makedirs("eval", exist_ok=True)
    rows_out = []
    print(f"{'request':54s}{'status':>7}{'rows':>7}{'cold ms':>9}{'median':>8}{'min':>7}{'max':>7}")
    for label, path in REQUESTS + EXTRA:
        status, cold, nrows, size = once(path)
        runs = [cold] + [once(path)[1] for _ in range(REPEATS - 1)]
        row = [label, path, status, nrows if nrows is not None else "", size, round(cold),
               round(statistics.median(runs)), round(min(runs)), round(max(runs))]
        rows_out.append(row)
        print(f"{label:54s}{status:>7}{str(row[3]):>7}{row[5]:>9}{row[6]:>8}{row[7]:>7}{row[8]:>7}")
    head = ["request", "path", "status", "result_rows", "bytes", "cold_ms", "median_ms", "min_ms", "max_ms"]
    with open("eval/perf.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows_out)
    with open("eval/perf.md", "w") as f:
        f.write(f"# API timing ({REPEATS} runs per request, milliseconds)\n\nMachine: {machine()}\n\n")
        f.write("| Request | Status | Rows | Cold | Median | Min | Max |\n|---|---:|---:|---:|---:|---:|---:|\n")
        for r in rows_out:
            f.write(f"| {r[0]} | {r[2]} | {r[3]} | {r[5]} | {r[6]} | {r[7]} | {r[8]} |\n")
    bad = [r[0] for r in rows_out if r[2] != 200]
    print(f"\nMachine: {machine()}\nWrote eval/perf.csv and eval/perf.md")
    if bad:
        print("NOT 200:", ", ".join(bad))


if __name__ == "__main__":
    main()
