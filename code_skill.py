"""
DEPRECATED (Tier 1.5): superseded by student_lm.StudentLM.

CodeSkill parses a task string ("Create X that prints Y") directly into
the correct answer (print("Y")) -- it can never get a task wrong. That
makes the skill mastery tracking introduced in Tier 1 meaningless for
any skill CodeSkill executes: there's nothing to actually practice if
the "student" already knows the answer by construction.

run.py now uses student_lm.StudentLM instead, which parses the same
task shape but routes the actual code-writing through a fallible
"attempt" step (see StudentLM._attempt_code), so mastery has something
real to measure.

Left in place for reference / in case anything external still imports
CodeSkill directly.
"""

from pathlib import Path
from config import WORKSPACE_DIR


class CodeSkill:

    def can_handle(
        self,
        task
    ):
        return (
            "Create" in task
            and ".py" in task
            and "prints" in task
        )

    def execute(
        self,
        task
    ):

        parts = task.split()
        filename = None
        for word in parts:
            if word.endswith(
                ".py"
            ):
                filename = word
                break

        if filename is None:
            return

        _, _, output = task.partition("prints")
        output = output.strip()

        Path(
            WORKSPACE_DIR / filename
        ).write_text(
            f'print("{output}")\n'
        )
