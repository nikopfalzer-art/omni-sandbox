#!/usr/bin/env python3

import json
import subprocess
import sys
import shutil
from pathlib import Path
from datetime import datetime

# Allow `from skill_manager import SkillManager` whether this script is
# invoked as mentor/run_vision_task.py (the layout referenced by
# TESTING_GUIDE.md / test_vision_system.sh) or run directly from the
# project root where skill_manager.py lives.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from skill_manager import SkillManager
except ImportError:
    SkillManager = None


def ensure_v1_initialized():
    """
    Ensure digital_text_v1.pt exists.
    If not, initialize from weights.pt or eyes.pt
    """
    v1_path = Path(
        "organs/eyes/models/digital_text/digital_text_v1.pt"
    )
    
    if v1_path.exists():
        return True
    
    # Try to copy from weights.pt
    weights_path = Path(
        "organs/eyes/models/digital_text/weights.pt"
    )
    
    if weights_path.exists():
        print(
            "Initializing digital_text_v1.pt "
            "from weights.pt..."
        )
        shutil.copy(weights_path, v1_path)
        return True
    
    # Try to copy from eyes.pt
    eyes_path = Path(
        "organs/eyes/eyes.pt"
    )
    
    if eyes_path.exists():
        print(
            "Initializing digital_text_v1.pt "
            "from eyes.pt..."
        )
        shutil.copy(eyes_path, v1_path)
        return True
    
    raise FileNotFoundError(
        "Cannot initialize v1 model.\n"
        "Missing: weights.pt or eyes.pt\n"
        "Run training first."
    )


def load_model_config(
    config_path="organs/eyes/model_config.json"
):
    """Load model versioning configuration."""
    config_path = Path(config_path)
    if config_path.exists():
        return json.loads(
            config_path.read_text()
        )
    return {
        "active_model": "digital_text_v1.pt",
        "current_version": 1,
        "history": [],
    }


def save_model_config(
    config,
    config_path="organs/eyes/model_config.json"
):
    """Save model versioning configuration."""
    config_path = Path(config_path)
    config_path.write_text(
        json.dumps(config, indent=2)
    )


def get_active_model_path():
    """Get full path to active model."""
    config = load_model_config()
    model_dir = Path(
        "organs/eyes/models/digital_text"
    )
    return str(
        model_dir / config["active_model"]
    )


def get_candidate_model_path():
    """Get full path to candidate model."""
    model_dir = Path(
        "organs/eyes/models/digital_text"
    )
    return str(
        model_dir / "digital_text_candidate.pt"
    )


def promote_candidate():
    """
    Promote candidate to new versioned model.
    Returns new version number.
    """
    config = load_model_config()
    current_version = config["current_version"]
    new_version = current_version + 1
    new_model_name = (
        f"digital_text_v{new_version}.pt"
    )

    # Move candidate to versioned
    candidate_path = Path(
        get_candidate_model_path()
    )
    versioned_path = Path(
        "organs/eyes/models/digital_text"
    ) / new_model_name

    if candidate_path.exists():
        candidate_path.rename(versioned_path)

    # Update config
    config["active_model"] = new_model_name
    config["current_version"] = new_version

    save_model_config(config)

    return new_version


def store_model_history(
    version,
    accuracy,
    parent_version,
    reason
):
    """
    Store model version metadata to history.
    
    Example:
    {
        "version": 2,
        "accuracy": 81.2,
        "parent": 1,
        "reason": "l vs 1 confusion",
        "timestamp": "2026-06-19T..."
    }
    """
    history_file = Path(
        "state/model_history.jsonl"
    )
    history_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    record = {
        "version": version,
        "accuracy": accuracy,
        "parent": parent_version,
        "reason": reason,
        "timestamp": datetime.now().isoformat(),
    }

    with open(history_file, "a") as f:
        f.write(json.dumps(record) + "\n")

    return record


def generate_promotion_reflection(
    expected,
    observed,
    accuracy_before,
    accuracy_after,
    improvement
):
    """
    Generate reflection after successful promotion.
    
    Example outputs:
    - "Targeted practice on l vs 1 improved accuracy by 6.2%."
    - "Additional samples helped visual discrimination."
    """
    templates = [
        f"Targeted practice on '{expected}' vs '{observed}' "
        f"improved accuracy by {improvement:.1f}%.",
        
        f"Additional samples helped distinguish "
        f"'{expected}' from '{observed}'. "
        f"Accuracy: {accuracy_before:.1f}% → {accuracy_after:.1f}%.",
        
        f"Visual discrimination for '{expected}' and '{observed}' "
        f"improved significantly ({improvement:+.1f} points).",
    ]

    # Use first template for now
    reflection = templates[0]

    return reflection


def store_reflection(reflection_text):
    """Store reflection to state/reflections.jsonl"""
    reflections_file = Path(
        "state/reflections.jsonl"
    )
    reflections_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    reflection = {
        "reflection": reflection_text,
        "timestamp": datetime.now().isoformat(),
    }

    with open(reflections_file, "a") as f:
        f.write(json.dumps(reflection) + "\n")

    return reflection


def parse_task(task_file):
    """
    Parse task file (either .txt or .json) and extract
    expected, observed, and sample count.
    """
    task_path = Path(task_file)

    if task_path.suffix == ".json":
        with open(task_path) as f:
            task = json.load(f)
        return {
            "expected": task["expected"],
            "observed": task["observed"],
            "extra_samples": task.get(
                "extra_samples",
                500
            ),
            "goal": task.get("goal", ""),
        }

    elif task_path.suffix == ".txt":
        # Parse text file for Expected/Observed
        with open(task_path) as f:
            content = f.read()

        expected = None
        observed = None

        for line in content.split("\n"):
            if line.startswith("Expected:"):
                expected = line.split(":")[1].strip()
            elif line.startswith("Observed:"):
                observed = line.split(":")[1].strip()

        if not expected or not observed:
            raise ValueError(
                f"Could not parse "
                f"Expected/Observed "
                f"from {task_file}"
            )

        return {
            "expected": expected,
            "observed": observed,
            "extra_samples": 500,
            "goal": "",
        }

    else:
        raise ValueError(
            f"Unknown task format: "
            f"{task_path.suffix}"
        )


def run_command(
    cmd,
    description
):
    """Run a shell command and report status."""
    print()
    print(f"{'=' * 50}")
    print(f"→ {description}")
    print(f"{'=' * 50}")
    print(f"$ {cmd}")
    print()

    result = subprocess.run(
        cmd,
        shell=True
    )

    if result.returncode != 0:
        print(
            f"ERROR: {description} "
            f"failed with code "
            f"{result.returncode}"
        )
        return False

    return True


def count_confusion_errors(
    expected_char,
    observed_char,
    errors_file="state/vision_errors.jsonl"
):
    """
    Count how many times the expected/observed
    confusion occurred in the errors log.
    """
    errors_path = Path(errors_file)
    if not errors_path.exists():
        return 0
    
    count = 0
    with open(errors_path) as f:
        for line in f:
            try:
                error = json.loads(line)
                if (error.get("expected") == expected_char and
                    error.get("observed") == observed_char):
                    count += 1
            except json.JSONDecodeError:
                continue
    
    return count


def store_report(
    task,
    task_file
):
    """
    Store structured JSON report of the vision task
    in state/vision_reports.jsonl
    """
    reports_file = Path(
        "state/vision_reports.jsonl"
    )
    reports_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Count actual confusion errors
    error_count = count_confusion_errors(
        task["expected"],
        task["observed"]
    )

    # Build structured report
    report = {
        "type": "vision_confusion",
        "timestamp": datetime.now().isoformat(),
        "task_file": str(task_file),
        "expected": task["expected"],
        "observed": task["observed"],
        "count": error_count,
        "extra_samples": task["extra_samples"],
        "goal": task.get("goal", ""),
    }

    # Append to JSONL
    with open(reports_file, "a") as f:
        f.write(json.dumps(report) + "\n")

    return report


def main(task_file):
    """Execute a vision task with candidate training,
    benchmarking, and automatic promotion."""
    print()
    print("=" * 50)
    print("VISION TASK EXECUTOR: MODEL PROMOTION")
    print("=" * 50)
    print()

    # Initialize v1 model if needed
    try:
        ensure_v1_initialized()
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        return 1

    # Parse task
    try:
        task = parse_task(task_file)
    except Exception as e:
        print(f"ERROR: {e}")
        return 1

    print(f"Task: {task['goal']}")
    print(
        f"Expected: {task['expected']}"
    )
    print(
        f"Observed: {task['observed']}"
    )
    print(
        f"Samples: {task['extra_samples']}"
    )
    print()

    # Step 1-2: Generate samples
    cmds = [
        (
            f"python "
            f"tools/generate_digital_text_dataset.py "
            f"--char {task['expected']} "
            f"--count "
            f"{task['extra_samples']}",
            "Generate samples"
        ),
        (
            f"python "
            f"tools/generate_digital_text_dataset.py "
            f"--char {task['observed']} "
            f"--count "
            f"{task['extra_samples']}",
            "Generate samples"
        ),
    ]

    for cmd, desc in cmds:
        if not run_command(cmd, desc):
            return 1

    # Step 3: Train CANDIDATE model
    print()
    print(f"{'=' * 50}")
    print("→ Train candidate model")
    print(f"{'=' * 50}")
    
    candidate_cmd = (
        "python organs/eyes/train_digital_text.py "
        "digital_text_candidate.pt"
    )
    print(f"$ {candidate_cmd}")
    print()
    
    result = subprocess.run(
        candidate_cmd,
        shell=True
    )
    
    if result.returncode != 0:
        print("ERROR: Candidate training failed")
        return 1

    # Step 4: Benchmark comparison
    print()
    print(f"{'=' * 50}")
    print("→ Benchmark comparison")
    print(f"{'=' * 50}")
    print()

    active_model = get_active_model_path()
    candidate_model = get_candidate_model_path()

    compare_cmd = [
        "python",
        "organs/eyes/benchmark_compare.py",
        active_model,
        candidate_model,
        "--json"
    ]

    result = subprocess.run(
        compare_cmd,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print("ERROR: Benchmark comparison failed")
        print(result.stderr)
        return 1

    # Parse comparison results
    try:
        comparison = json.loads(
            result.stdout
        )
    except json.JSONDecodeError:
        print("ERROR: Could not parse comparison")
        print("STDOUT:", result.stdout)
        return 1

    # Step 5: Promotion decision & execute
    print()
    print(f"{'=' * 50}")
    print("→ Promotion decision")
    print(f"{'=' * 50}")
    print()

    winner = comparison.get("winner")
    improvement = comparison.get(
        "improvement",
        0
    )

    active_accuracy = (
        comparison.get("active", {})
        .get("letter_accuracy", 0)
    )
    candidate_accuracy = (
        comparison.get("candidate", {})
        .get("letter_accuracy", 0)
    )

    if winner == "candidate":
        print("✓ PROMOTE: Candidate wins!")
        
        # Promote candidate
        new_version = promote_candidate()
        print(
            f"New active model: "
            f"digital_text_v{new_version}.pt"
        )
        
        # Store model history
        config = load_model_config()
        history_record = store_model_history(
            version=new_version,
            accuracy=candidate_accuracy,
            parent_version=new_version - 1,
            reason=f"Targeted practice: "
                   f"{task['expected']} vs {task['observed']}"
        )
        print(
            f"Stored history: v{new_version} "
            f"({candidate_accuracy:.1f}%)"
        )
        
        # Generate reflection
        reflection_text = (
            generate_promotion_reflection(
                task['expected'],
                task['observed'],
                active_accuracy,
                candidate_accuracy,
                improvement
            )
        )
        store_reflection(reflection_text)
        print(f"Reflection: {reflection_text}")
        
    elif winner == "tie":
        print("← KEEP ACTIVE: No improvement")
    else:
        print("✗ REJECT: Active model is better")

    print()

    # Tier 1: feed the resulting accuracy into the shared skill mastery
    # log so the curriculum engine can see "vision.digital_text" mastery
    # alongside coding skills, even though vision tasks are executed by
    # this script rather than run.py. Use whichever model ended up
    # active (candidate accuracy if promoted, otherwise the accuracy
    # the active model already had) so mastery reflects current reality.
    record_accuracy = (
        candidate_accuracy
        if winner == "candidate"
        else active_accuracy
    )
    if SkillManager is not None:
        skill_manager = SkillManager()
        skill_manager.record_mastery(
            "vision.digital_text",
            record_accuracy / 100.0,
            source="vision_benchmark",
        )
        print(
            f"Skill mastery recorded: "
            f"vision.digital_text = {record_accuracy / 100.0:.2f}"
        )
        print()

    # Step 6: Store structured report
    print(f"{'=' * 50}")
    print("→ Store report")
    print(f"{'=' * 50}")
    
    report = store_report(
        task,
        task_file
    )
    
    print()
    print("Structured report stored:")
    print(json.dumps(
        report,
        indent=2
    ))

    print()
    print("=" * 50)
    print("✓ TASK COMPLETE")
    print("=" * 50)
    print()

    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(
            "Usage: python "
            "mentor/run_vision_task.py "
            "<task_file>"
        )
        print()
        print(
            "Example: python "
            "mentor/run_vision_task.py "
            "tasks/vision_task_001.txt"
        )
        sys.exit(1)

    sys.exit(main(sys.argv[1]))
