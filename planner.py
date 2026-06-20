"""
DEPRECATED (Tier 1): superseded by curriculum.py.

This module is the pre-Tier-1 planner: a fixed GOAL_TASKS table walked
in a fixed order, with no notion of mastery. agent.py and run.py no
longer import this -- they use curriculum.Curriculum, which asks
skill_manager.SkillManager for whichever tracked skill currently has
the lowest mastery and turns *that* into the next goal, instead of
working through this static dict.

Left in place (rather than deleted) for reference and in case anything
external still imports GOAL_TASKS directly.
"""

from config import GOALS_DIR, GOALS_COMPLETED_FILE

GOAL_TEMPLATE = "Learn {topic}"
TASK_PROMPT = "Create {filename} that prints {output}"

GOAL_TASKS = {
    "Learn Python": [
        ("hello.py", "hello"),
        ("cat.py", "meow"),
    ],
    "Learn Testing": [
        ("test.py", "testing"),
    ],
    "Learn Automation": [
        ("automate.py", "automated"),
    ],
    "Learn Multi-File Programs": [
        ("alpha.py", "alpha"),
        ("beta.py", "beta"),
    ],
    "Learn Generic Coding": [
        ("fox.py", "floof"),
    ],
}


def _safe_name(value):
    return value.lower().replace(" ", "_")


def _task_prompt(filename, output):
    return TASK_PROMPT.format(
        filename=filename,
        output=output
    )


class Planner:

    def generate_tasks(
        self,
        goal
    ):

        if goal in GOAL_TASKS:
            return [
                _task_prompt(filename, output)
                for filename, output in GOAL_TASKS[goal]
            ]

        if goal.startswith("Learn "):
            topic = goal[len("Learn "):].strip()
            filename = f"{_safe_name(topic)}.py"
            output = _safe_name(topic)
            return [
                _task_prompt(filename, output)
            ]

        return []

    def goal_completed(
        self,
        goal
    ):

        try:

            with open(
                GOALS_COMPLETED_FILE
            ) as f:

                completed = (
                    f.read().splitlines()
                )

        except FileNotFoundError:

            return False

        return goal in completed

    def complete_goal(
        self,
        goal
    ):

        GOALS_DIR.mkdir(parents=True, exist_ok=True)
        with open(
            GOALS_COMPLETED_FILE,
            "a"
        ) as f:

            f.write(
                f"{goal}\n"
            )