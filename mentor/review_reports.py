#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime


def read_reports(reports_file="state/vision_reports.jsonl"):
    """
    Read all vision reports and return as list
    ordered by timestamp.
    """
    reports_path = Path(reports_file)
    if not reports_path.exists():
        print(
            f"WARNING: {reports_file} "
            f"does not exist yet"
        )
        return []

    reports = []
    with open(reports_path) as f:
        for line in f:
            try:
                report = json.loads(line)
                reports.append(report)
            except json.JSONDecodeError:
                continue

    return reports


def group_reports_by_pair(reports):
    """
    Group reports by confusion pair
    (expected, observed).
    
    Returns dict mapping
    (expected, observed) -> list of reports
    """
    pairs = defaultdict(list)

    for report in reports:
        expected = report.get("expected")
        observed = report.get("observed")

        if expected and observed:
            key = (expected, observed)
            pairs[key].append(report)

    return pairs


def analyze_pair(
    pair,
    reports
):
    """
    Analyze a single confusion pair across
    multiple intervention attempts.
    
    Returns (initial_count, final_count,
    successful)
    """
    if len(reports) < 2:
        # Need at least 2 reports to detect change
        return None

    # Sort by timestamp
    sorted_reports = sorted(
        reports,
        key=lambda r: r.get(
            "timestamp",
            ""
        )
    )

    initial_count = (
        sorted_reports[0].get("count", 0)
    )
    final_count = (
        sorted_reports[-1].get("count", 0)
    )

    # Successful if count decreased
    successful = final_count < initial_count

    return (
        initial_count,
        final_count,
        successful,
        sorted_reports[0],
        sorted_reports[-1],
    )


def generate_reflections(
    pair,
    analysis
):
    """
    Generate reflection text for a pair
    based on success/failure of intervention.
    """
    if analysis is None:
        return None

    expected, observed = pair
    initial_count, final_count, \
        successful, \
        initial_report, \
        final_report = analysis

    if successful:
        reflection = (
            f"Additional samples helped "
            f"distinguish '{expected}' "
            f"from '{observed}' "
            f"({initial_count}→{final_count})."
        )
    else:
        reflection = (
            f"Additional samples did not "
            f"improve '{expected}' vs "
            f"'{observed}' confusion "
            f"({initial_count}→{final_count})."
        )

    return reflection


def store_reflections(reflections):
    """
    Append reflections to
    state/reflections.jsonl
    """
    reflections_file = Path(
        "state/reflections.jsonl"
    )
    reflections_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(reflections_file, "a") as f:
        for reflection in reflections:
            if reflection:
                f.write(
                    json.dumps(reflection) + "\n"
                )


def main():
    """Review vision reports and generate
    reflections."""

    print()
    print("=" * 40)
    print("VISION REPORT REVIEWER")
    print("=" * 40)
    print()

    # Step 1: Read reports
    reports = read_reports()

    if not reports:
        print("No vision reports found.")
        return 0

    print(
        f"Found {len(reports)} "
        f"vision reports"
    )
    print()

    # Step 2: Group by confusion pair
    pairs = group_reports_by_pair(reports)

    print(
        f"Tracking {len(pairs)} "
        f"confusion pairs"
    )
    print()

    # Step 3: Analyze each pair
    reflections_to_store = []

    for pair in sorted(pairs.keys()):
        expected, observed = pair
        pair_reports = pairs[pair]

        print(
            f"Pair: '{expected}' → "
            f"'{observed}'"
        )
        print(
            f"  Reports: {len(pair_reports)}"
        )

        analysis = analyze_pair(
            pair,
            pair_reports
        )

        if analysis:
            initial_count, final_count, \
                successful, \
                initial_report, \
                final_report = analysis

            status = (
                "✓ SUCCESS"
                if successful
                else "✗ FAILED"
            )

            print(
                f"  {status}: "
                f"{initial_count}→{final_count}"
            )

            # Generate reflection
            reflection_text = \
                generate_reflections(
                    pair,
                    analysis
                )

            if reflection_text:
                reflection_obj = {
                    "reflection": (
                        reflection_text
                    ),
                }
                reflections_to_store.append(
                    reflection_obj
                )

                print(
                    f"  Reflection: "
                    f"{reflection_text}"
                )
        else:
            print(
                "  (Only 1 report, "
                "skipping analysis)"
            )

        print()

    # Step 4: Store reflections
    if reflections_to_store:
        store_reflections(
            reflections_to_store
        )

        print("=" * 40)
        print(
            f"Stored {len(reflections_to_store)} "
            f"reflections"
        )
        print("=" * 40)
        print()
    else:
        print(
            "No new reflections "
            "to store."
        )
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
