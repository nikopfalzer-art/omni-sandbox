import subprocess
import sys
from config import WORKSPACE_DIR


def run_test(
    test_file
):

    result = subprocess.run(
        [
            sys.executable,
            test_file
        ]
    )

    return result.returncode == 0


def run_output_check(filename, expected_output):
    """
    Tier 1.5: generic grading for StudentLM's attempts. Runs
    workspace/<filename> and checks both that it executed cleanly
    (no syntax error, no traceback) and that stdout matches exactly.

    This replaces needing a hand-written tests/test_NNN.py fixture per
    skill -- config.SKILL_TREE already records the expected output for
    every curriculum-driven task, so grading can be derived from that
    directly instead of duplicated into a separate fixture file. Used
    in place of run_test() for any task whose filename matches a
    SKILL_TREE entry; run_test() is kept as-is for anything else
    (vision fixtures, test_eyes.py, etc.) that already depends on it.
    """
    target = WORKSPACE_DIR / filename

    if not target.exists():
        return False

    result = subprocess.run(
        [sys.executable, str(target)],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        return False

    return result.stdout.strip() == expected_output
