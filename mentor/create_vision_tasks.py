import json
from pathlib import Path

GOALS_FILE = Path(
    "state/vision_goals.jsonl"
)

TASKS_DIR = Path("tasks")

TASKS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# Find the next task number
task_numbers = []
for f in TASKS_DIR.glob(
    "vision_task_*.txt"
):
    try:
        num = int(
            f.stem.split("_")[2]
        )
        task_numbers.append(num)
    except (ValueError, IndexError):
        pass

next_num = (
    max(task_numbers) + 1
    if task_numbers
    else 1
)

task_count = 0

with open(GOALS_FILE) as f:
    for line in f:
        goal = json.loads(line)

        if (
            goal.get("type")
            != "vision_confusion"
        ):
            continue

        task_count += 1

        # Build task steps
        steps = [
            "# Vision Confusion Task",
            f"# Goal: {goal['goal']}",
            "",
            f"Goal: {goal['goal']}",
            f"Expected: {goal['expected']}",
            f"Observed: {goal['observed']}",
            f"Error Count: {goal['errors']}",
            "",
            "Steps:",
            (
                f"1. Generate "
                f"{goal['extra_samples']} "
                f"{goal['expected']} samples"
            ),
            (
                f"2. Generate "
                f"{goal['extra_samples']} "
                f"{goal['observed']} samples"
            ),
            "3. Retrain digital_text model",
            "4. Run benchmark",
            "5. Review vision_reports.jsonl",
            "",
            "Commands:",
            (
                f"  python "
                f"tools/generate_digital_text_dataset.py "
                f"--char {goal['expected']} "
                f"--count "
                f"{goal['extra_samples']}"
            ),
            (
                f"  python "
                f"tools/generate_digital_text_dataset.py "
                f"--char {goal['observed']} "
                f"--count "
                f"{goal['extra_samples']}"
            ),
            (
                f"  python "
                f"organs/eyes/train_digital_text.py"
            ),
            (
                f"  python "
                f"organs/eyes/benchmark.py"
            ),
        ]

        # Write task file
        task_file = (
            TASKS_DIR
            / f"vision_task_"
            f"{next_num:03d}.txt"
        )

        with open(task_file, "w") as tf:
            tf.write("\n".join(steps))

        print(
            f"Created {task_file}"
        )

        # Also write structured JSON task
        json_task_file = (
            TASKS_DIR
            / f"vision_task_"
            f"{next_num:03d}.json"
        )

        json_task = {
            "type": "vision_confusion",
            "expected": goal["expected"],
            "observed": goal["observed"],
            "errors": goal["errors"],
            "extra_samples": goal["extra_samples"],
            "goal": goal["goal"],
        }

        with open(json_task_file, "w") as jf:
            json.dump(json_task, jf, indent=2)

        print(
            f"Created {json_task_file}"
        )

        next_num += 1

print()
print(
    f"Created {task_count} "
    f"vision tasks"
)
