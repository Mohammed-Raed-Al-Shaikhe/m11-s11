"""Synthetic load generator for the M11-instrumented `api`.

Ramps concurrent requests across a sequence of load levels, captures per-level
latency samples, and queries `/metrics` for error counts. Writes a structured
results JSON consumable by `report_writer.py`.

Honors Track — TODO implementations required. See README.md for the contract.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
from dataclasses import asdict, dataclass
from typing import Iterable
import httpx
import time


@dataclass
class LoadLevelResult:
    """Per-load-level summary of one ramp step."""

    load_level: int
    requests_attempted: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
    error_rate: float


def percentile(samples: list[float], q: float) -> float:
    """Return the q-th percentile using the inclusive method."""
    if not samples:
        return 0.0

    if len(samples) == 1:
        return samples[0]

    if q == 0:
        return min(samples)

    if q == 100:
        return max(samples)

    percentiles = statistics.quantiles(
        samples,
        n=100,
        method="inclusive",
    )

    return percentiles[int(q) - 1]


async def run_one_request(client, base_url: str) -> tuple[float, bool]:
    start = time.perf_counter()

    try:
        response = await client.post(
            f"{base_url}/predict",
            json={},
        )

        latency_ms = (time.perf_counter() - start) * 1000

        return latency_ms, not response.is_success

    except httpx.HTTPError:
        latency_ms = (time.perf_counter() - start) * 1000
        return latency_ms, True


async def run_level(
    base_url: str,
    concurrency: int,
    requests_per_level: int,
) -> LoadLevelResult:

    semaphore = asyncio.Semaphore(concurrency)

    latencies = []
    errors = 0

    timeout = httpx.Timeout(10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:

        async def worker():
            async with semaphore:
                return await run_one_request(client, base_url)

        tasks = [
            asyncio.create_task(worker())
            for _ in range(requests_per_level)
        ]

        results = await asyncio.gather(*tasks)

    for latency, was_error in results:
        latencies.append(latency)
        if was_error:
            errors += 1

    return LoadLevelResult(
        load_level=concurrency,
        requests_attempted=requests_per_level,
        p50_ms=percentile(latencies, 50),
        p95_ms=percentile(latencies, 95),
        p99_ms=percentile(latencies, 99),
        error_rate=errors / requests_per_level,
    )

async def run_load_profile(
    base_url: str,
    load_levels: Iterable[int],
    requests_per_level: int,
) -> list[LoadLevelResult]:

    results = []

    for level in load_levels:
        print(f"Running load level {level}")

        result = await run_level(
            base_url,
            level,
            requests_per_level,
        )

        results.append(result)

    return results


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="M11 Stretch-Tue load generator")
    p.add_argument("--base-url", required=True, help="Target API base URL")
    p.add_argument(
        "--load-levels",
        default="1,5,10,25,50",
        help="Comma-separated concurrency levels to ramp through",
    )
    p.add_argument("--requests-per-level", type=int, default=100)
    p.add_argument("--output", default="latency_results.json")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    levels = [int(x) for x in args.load_levels.split(",")]
    results = asyncio.run(
        run_load_profile(args.base_url, levels, args.requests_per_level)
    )
    with open(args.output, "w") as f:
        json.dump({"results": [asdict(r) for r in results]}, f, indent=2)
    print(f"Wrote {args.output} ({len(results)} levels)")


if __name__ == "__main__":
    main()
