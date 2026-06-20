import json

from collections import Counter
from pathlib import Path

MIN_ERRORS = 3

counter = Counter()

with open(
    "state/vision_errors.jsonl"
) as f:

    for line in f:

        error = json.loads(
            line
        )

        pair = (
            error["expected"],
            error["observed"]
        )

        counter[pair] += 1

print()

print(
    "MOST COMMON ERRORS"
)

print(
    "-" * 20
)

goals = []

for (
    expected,
    observed
), count in counter.most_common():

    print(
        f"{expected} -> "
        f"{observed}: "
        f"{count}"
    )

    if count < MIN_ERRORS:
        continue

    # Create goal for this confusion
    goal = {
        "type": "vision_confusion",
        "goal": (
            f"Distinguish "
            f"{expected} from {observed}"
        ),
        "expected": expected,
        "observed": observed,
        "errors": count,
        "extra_samples": 500,
    }
    goals.append(goal)

print()
print(
    "REMEDIATION STEPS"
)
print(
    "-" * 20
)
print()

for goal in goals:
    print(
        f"Goal: {goal['goal']}"
    )
    print(
        f"  - Generate 500 extra "
        f"{goal['expected']} samples"
    )
    print(
        f"  - Generate 500 extra "
        f"{goal['observed']} samples"
    )
    print(
        f"  - Retrain model"
    )
    print()

# Save goals for later
goals_file = Path(
    "state/vision_goals.jsonl"
)
with open(goals_file, "w") as f:
    for goal in goals:
        f.write(json.dumps(goal) + "\n")

print(
    f"Goals saved to "
    f"{goals_file}"
)
