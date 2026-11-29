#!/usr/bin/env python3
"""
parse_results.py – Aggregate eBPF Bench results into publication-ready tables.

Usage:
  python3 scripts/parse_results.py
  python3 scripts/parse_results.py --set a
  python3 scripts/parse_results.py --set b --format latex
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET_A_RESULTS = ROOT / "experiments" / "set-a-ringbuf-vs-perf" / "results"
SET_B_RESULTS = ROOT / "experiments" / "set-b-xdp-tc-fentry" / "results"


def find_latest_summary(results_dir: Path) -> Path | None:
    files = sorted(results_dir.glob("summary-*.csv"), reverse=True)
    return files[0] if files else None


def parse_percentile_block(text: str) -> dict[str, float]:
    out = {}
    for key, pat in [
        ("mean_ns", r"mean_ns\s*:\s*([\d.]+)"),
        ("p50_ns", r"p50_ns\s*:\s*([\d.]+)"),
        ("p99_ns", r"p99_ns\s*:\s*([\d.]+)"),
        ("p99.9_ns", r"p99\.9_ns\s*:\s*([\d.]+)"),
        ("p99.99_ns", r"p99\.99_ns\s*:\s*([\d.]+)"),
    ]:
        m = re.search(pat, text)
        if m:
            out[key] = float(m.group(1))
    return out


def parse_perf_stat(text: str) -> dict[str, float]:
    out = {}
    for key, pat in [
        ("cycles", r"([\d,]+)\s+cycles"),
        ("instructions", r"([\d,]+)\s+instructions"),
        ("cache_misses", r"([\d,]+)\s+cache-misses"),
        ("l1_misses", r"([\d,]+)\s+L1-dcache-load-misses"),
        ("llc_misses", r"([\d,]+)\s+LLC-load-misses"),
    ]:
        m = re.search(pat, text)
        if m:
            out[key] = float(m.group(1).replace(",", ""))
    if "cycles" in out and "instructions" in out and out["cycles"] > 0:
        out["ipc"] = out["instructions"] / out["cycles"]
    return out


def load_csv_summary(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def print_table(headers: list[str], rows: list[list], fmt: str = "markdown") -> None:
    if fmt == "latex":
        print("\\begin{tabular}{" + "l" * len(headers) + "}")
        print(" \\hline")
        print(" & ".join(headers) + " \\\\")
        print(" \\hline")
        for row in rows:
            print(" & ".join(str(c) for c in row) + " \\\\")
        print(" \\hline")
        print("\\end{tabular}")
        return

    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        print("| " + " | ".join(str(c) for c in row) + " |")


def process_set_a(fmt: str) -> None:
    print("\n## Experiment Set A – Summary CSV\n")
    summary = find_latest_summary(SET_A_RESULTS)
    if not summary:
        print("(no summary-*.csv found)")
    else:
        rows_data = load_csv_summary(summary)
        headers = list(rows_data[0].keys()) if rows_data else []
        rows = [[r.get(h, "") for h in headers] for r in rows_data]
        print_table(headers, rows, fmt)
        print(f"\n_Source: {summary.name}_")

    print("\n## Experiment Set A – Producer Latency (from .txt)\n")
    headers = ["file", "mean_ns", "p50_ns", "p99_ns", "p99.9_ns"]
    rows = []
    for txt in sorted(SET_A_RESULTS.glob("*.txt")):
        if "sample-" in txt.name:
            continue
        text = txt.read_text(errors="replace")
        pct = parse_percentile_block(text)
        if pct:
            rows.append([
                txt.name,
                pct.get("mean_ns", ""),
                pct.get("p50_ns", ""),
                pct.get("p99_ns", ""),
                pct.get("p99.9_ns", ""),
            ])
    if rows:
        print_table(headers, rows, fmt)
    else:
        print("(no producer latency blocks found)")


def process_set_b(fmt: str) -> None:
    print("\n## Experiment Set B – Summary CSV\n")
    summary = find_latest_summary(SET_B_RESULTS)
    if not summary:
        print("(no summary-*.csv found)")
    else:
        rows_data = load_csv_summary(summary)
        headers = list(rows_data[0].keys()) if rows_data else []
        rows = [[r.get(h, "") for h in headers] for r in rows_data]
        print_table(headers, rows, fmt)
        print(f"\n_Source: {summary.name}_")

    print("\n## Experiment Set B – perf stat (IPC / cache-misses)\n")
    headers = ["file", "cycles", "instructions", "ipc", "cache_misses", "llc_misses"]
    rows = []
    for txt in sorted(SET_B_RESULTS.glob("*-perf-*.txt")):
        text = txt.read_text(errors="replace")
        perf = parse_perf_stat(text)
        if perf:
            rows.append([
                txt.name,
                f"{perf.get('cycles', 0):.0f}",
                f"{perf.get('instructions', 0):.0f}",
                f"{perf.get('ipc', 0):.2f}",
                f"{perf.get('cache_misses', 0):.0f}",
                f"{perf.get('llc_misses', 0):.0f}",
            ])
    if rows:
        print_table(headers, rows, fmt)
    else:
        print("(no perf stat files found)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Parse eBPF Bench results")
    ap.add_argument("--set", choices=["a", "b", "all"], default="all")
    ap.add_argument("--format", choices=["markdown", "latex"], default="markdown")
    args = ap.parse_args()

    if args.set in ("a", "all"):
        process_set_a(args.format)
    if args.set in ("b", "all"):
        process_set_b(args.format)
    return 0


if __name__ == "__main__":
    sys.exit(main())
