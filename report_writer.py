"""Generate the latency-profile report + chart from `load_generator.py` output.

Reads `latency_results.json` (the structure written by load_generator.py),
renders a matplotlib chart of p50/p95/p99 vs load level, and emits a one-page
Markdown report containing the chart reference and a per-load-level table.

Honors Track — TODO implementations required. See README.md for the contract.
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Any
import matplotlib.pyplot as plt


def load_results(path: str) -> list[dict[str, Any]]:
    """Read the load-generator output and return its results list."""

    try:
        with open(path, "r") as f:
            data = json.load(f)

        if "results" not in data:
            raise ValueError("JSON does not contain a 'results' field.")

        return data["results"]

    except FileNotFoundError:
        raise FileNotFoundError(f"Results file not found: {path}")

    except json.JSONDecodeError:
        raise ValueError(f"Malformed JSON file: {path}")


def render_chart(results: list[dict[str, Any]], chart_path: str) -> None:

    load = [r["load_level"] for r in results]
    p50 = [r["p50_ms"] for r in results]
    p95 = [r["p95_ms"] for r in results]
    p99 = [r["p99_ms"] for r in results]

    plt.figure(figsize=(8,5))

    plt.plot(load, p50, marker="o", label="p50")
    plt.plot(load, p95, marker="o", label="p95")
    plt.plot(load, p99, marker="o", label="p99")

    plt.xlabel("Load Level")
    plt.ylabel("Latency (ms)")
    plt.title("Latency vs Load")
    plt.grid(True)
    plt.legend()

    # Find latency knee
    knee_index = 0
    threshold = 20

    for i in range(1, len(p95)):
        if (p95[i] - p95[i-1]) > threshold:
            knee_index = i
            break

    plt.annotate(
        "Latency Knee",
        (load[knee_index], p95[knee_index]),
        textcoords="offset points",
        xytext=(10,10),
        arrowprops=dict(arrowstyle="->")
    )

    plt.tight_layout()
    plt.savefig(chart_path)
    plt.close()


def render_report(
    results: list[dict[str, Any]],
    chart_relpath: str,
    report_path: str,
) -> None:

    p95 = [r["p95_ms"] for r in results]

    threshold = 20
    knee = results[0]
    derivative = 0

    for i in range(1, len(results)):
        diff = p95[i] - p95[i-1]

        if diff > threshold:
            knee = results[i]
            derivative = diff
            break

    lines = []

    lines.append("# Latency Profile Report\n")

    lines.append(
        "This report summarizes the latency measurements collected during synthetic load profiling.\n"
    )

    lines.append("## Results\n")

    lines.append("| load_level | p50 | p95 | p99 | error_rate |")
    lines.append("|------------|-----|-----|-----|------------|")

    for r in results:
        lines.append(
            f"| {r['load_level']} | "
            f"{r['p50_ms']:.2f} | "
            f"{r['p95_ms']:.2f} | "
            f"{r['p99_ms']:.2f} | "
            f"{r['error_rate']:.2f} |"
        )

    lines.append("")

    lines.append("## Latency Chart\n")

    lines.append(f"![Latency vs Load]({chart_relpath})\n")

    lines.append("## Latency Knee\n")

    lines.append(
        f"The latency knee was identified at load level **{knee['load_level']}**. "
        f"A derivative threshold of **{threshold} ms** was used. "
        f"The observed p95 derivative at the knee was **{derivative:.2f} ms**."
    )

    lines.append("")

    lines.append("## Analysis\n")

    lines.append(
        "Latency generally increased with higher concurrent load. "
        "The p95 and p99 latency curves increased more rapidly than p50, "
        "indicating that tail latency becomes more significant under heavier "
        "traffic. Error rates remained low throughout the experiment, "
        "suggesting that the service maintained functional correctness while "
        "latency became the primary scalability concern."
    )

    with open(report_path, "w") as f:
        f.write("\n".join(lines))


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="M11 Stretch-Tue report writer")
    p.add_argument("--input", default="latency_results.json")
    p.add_argument("--report-out", default="latency-profile-report.md")
    p.add_argument("--chart-out", default="charts/latency-vs-load.png")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    results = load_results(args.input)

    os.makedirs(os.path.dirname(args.chart_out) or ".", exist_ok=True)

    render_chart(results, args.chart_out)

    chart_relpath = os.path.relpath(
        args.chart_out,
        start=os.path.dirname(args.report_out) or "."
    )

    # Convert Windows path separators to forward slashes for Markdown/Linux
    chart_relpath = chart_relpath.replace("\\", "/")

    render_report(results, chart_relpath, args.report_out)

    print(f"Wrote {args.report_out} and {args.chart_out}")


if __name__ == "__main__":
    main()
