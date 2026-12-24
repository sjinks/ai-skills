#!/usr/bin/env python3
"""Score previously collected primary-skill choices; never calls a model."""

import argparse
from collections import Counter
import json
from pathlib import Path


def load_rows(path):
    rows = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
            key = row["id"]
            if not isinstance(key, str) or not key or key in rows:
                raise ValueError("missing or repeated id")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{path}:{n}: invalid row: {exc}") from exc
        rows[key] = row
    return rows


def score(cases, predictions):
    extras = predictions.keys() - cases.keys()
    if extras:
        raise ValueError(f"unknown prediction ids: {', '.join(sorted(extras))}")
    groups = Counter()
    group_correct = Counter()
    outcomes = Counter()
    failures = []
    for key, case in cases.items():
        group = case["group"]
        expected = case["expected_primary"]
        groups[group] += 1
        predicted = predictions.get(key)
        if predicted is None:
            outcome = "missing"
            actual = None
        elif "primary_skill" not in predicted or not (
            predicted["primary_skill"] is None or isinstance(predicted["primary_skill"], str)
        ):
            raise ValueError(f"{key}: primary_skill must be a skill name or null")
        else:
            actual = predicted["primary_skill"]
            if actual == expected:
                outcome = "correct"
                group_correct[group] += 1
            elif expected is None:
                outcome = "false_activation"
            elif actual is None:
                outcome = "missed_activation"
            else:
                outcome = "wrong_skill"

        outcomes[outcome] += 1
        if outcome != "correct":
            failures.append({"id": key, "expected_primary": expected, "actual": actual, "outcome": outcome})

    total = len(cases)
    if not total:
        raise ValueError("no evaluation cases")
    return {
        "total": total,
        "correct": outcomes["correct"],
        "accuracy": outcomes["correct"] / total,
        "outcomes": dict(sorted(outcomes.items())),
        "groups": {key: {"correct": group_correct[key], "total": value} for key, value in sorted(groups.items())},
        "failures": failures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    try:
        cases = load_rows(Path(__file__).with_name("routing.jsonl"))
        predictions = load_rows(args.predictions)
        report = score(cases, predictions)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    # A low score is a valid measurement; a missing prediction is an incomplete run.
    return int(report["outcomes"].get("missing", 0) > 0)


if __name__ == "__main__":
    raise SystemExit(main())
