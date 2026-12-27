"""Compare detection backends: latency and entities found for the same text.

Usage:
    python scripts/benchmark_backends.py                      # regex only
    python scripts/benchmark_backends.py regex presidio
    python scripts/benchmark_backends.py regex gliner --runs 20 --json
    python scripts/benchmark_backends.py regex --text "Call me at 212 555 0147"

Backends other than regex need their extra (pip install "pii-firewall[presidio]")
and may download models on first use. A backend that cannot run is reported in
the table and does not stop the others.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter
from typing import Any

from privacy_firewall import create_firewall

BACKENDS = ["regex", "presidio", "hybrid", "gliner", "transformers", "opf", "nemotron"]
DEFAULT_TEXT = (
    "My name is John Doe, email john.doe@example.com, phone (212) 555-0147, "
    "SSN 123-45-6789. Card 4111 1111 1111 1111."
)


def benchmark(backend: str, text: str, language: str, profile: str, runs: int) -> dict[str, Any]:
    context = {"tenant_id": "benchmark", "case_id": "c", "thread_id": "t", "actor_id": "a"}
    try:
        start = time.perf_counter()
        firewall = create_firewall(profile, language=language, detector_backend=backend)
        result = firewall.anonymize(text=text, context=context)
        first_ms = (time.perf_counter() - start) * 1000

        timings = []
        for _ in range(runs):
            start = time.perf_counter()
            firewall.anonymize(text=text, context=context)
            timings.append((time.perf_counter() - start) * 1000)
    except Exception as exc:  # one broken backend must not hide the others
        return {"backend": backend, "error": f"{type(exc).__name__}: {exc}"}

    return {
        "backend": backend,
        "first_call_ms": round(first_ms, 2),
        "median_ms": round(statistics.median(timings), 2),
        "max_ms": round(max(timings), 2),
        "entities": dict(Counter(e["entity_type"] for e in result.trace.detected_entities)),
    }


def to_markdown(rows: list[dict[str, Any]]) -> str:
    lines = [
        "| Backend | First call (ms) | Median (ms) | Max (ms) | Entities |",
        "|---|---:|---:|---:|---|",
    ]
    for row in rows:
        if "error" in row:
            error = " ".join(row["error"].split()).replace("|", "/")
            lines.append(f"| {row['backend']} | - | - | - | {error} |")
            continue
        entities = ", ".join(f"{name} x{count}" for name, count in sorted(row["entities"].items()))
        lines.append(
            f"| {row['backend']} | {row['first_call_ms']} | {row['median_ms']} "
            f"| {row['max_ms']} | {entities or 'none'} |"
        )
    return "\n".join(lines)


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare the latency and the entities found by each detection backend."
    )
    parser.add_argument("backends", nargs="*", metavar="backend", help=", ".join(BACKENDS))
    parser.add_argument("--text", default=DEFAULT_TEXT)
    parser.add_argument("--language", default="en")
    parser.add_argument("--profile", default="generic")
    parser.add_argument("--runs", type=positive_int, default=10, help="calls after the first one")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    backends = args.backends or ["regex"]
    unknown = sorted(set(backends) - set(BACKENDS))
    if unknown:
        parser.error(f"unknown backend: {', '.join(unknown)}. Choose from {', '.join(BACKENDS)}")

    rows = [benchmark(b, args.text, args.language, args.profile, args.runs) for b in backends]
    print(json.dumps(rows, indent=2) if args.json else to_markdown(rows))
    return 1 if all("error" in row for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
