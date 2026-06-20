from pathlib import Path
from config import TASKS_DIR, TASKS_COMPLETED_FILE


class TaskManager:

    def __init__(self):

        self.tasks_dir = TASKS_DIR
        self.tasks_dir.mkdir(parents=True, exist_ok=True)

        self.completed_file = TASKS_COMPLETED_FILE

    def completed_tasks(
        self
    ):

        if not self.completed_file.exists():

            return set()

        return set(
            self.completed_file
            .read_text()
            .splitlines()
        )

    def goal_prefix(
        self,
        goal
    ):
        """Public accessor for the sanitized filename prefix a goal maps to."""
        return self._goal_prefix(goal)

    def _goal_prefix(
        self,
        goal
    ):
        # Goal text now includes characters like ":" and "." (e.g.
        # "Practice: coding.write_file") that are awkward or unsafe in
        # filenames on some filesystems, so sanitize more thoroughly
        # than the original space-only replace.
        safe = (
            goal.lower()
            .replace(":", "")
            .replace(".", "_")
            .replace(" ", "_")
        )
        while "__" in safe:
            safe = safe.replace("__", "_")

        return f"{safe}_"

    def tasks_for_goal(
        self,
        goal
    ):

        prefix = self._goal_prefix(goal)
        return [
            task
            for task in sorted(
                self.tasks_dir.glob(
                    f"{prefix}*.txt"
                )
            )
            if task != self.completed_file
        ]

    def goal_tasks_complete(
        self,
        goal
    ):

        tasks = self.tasks_for_goal(goal)
        if not tasks:
            return False

        completed = self.completed_tasks()
        return all(
            str(task) in completed
            for task in tasks
        )

    def next_task(
        self,
        goal=None
    ):

        completed = self.completed_tasks()

        tasks = sorted(
            self.tasks_dir.glob(
                "*.txt"
            )
        )

        prefix = None
        if goal is not None:
            prefix = self._goal_prefix(goal)

        for task in tasks:

            # tasks_dir also holds completed.txt itself (the log file),
            # which matches the *.txt glob but is not a task -- skip it
            # or it gets picked up, "completed", and appended to itself.
            if task == self.completed_file:
                continue

            if prefix and not task.name.startswith(prefix):
                continue

            if str(task) not in completed:

                return task

        return None

    def read_task(
        self,
        task_path
    ):

        return task_path.read_text()

    def complete_task(
        self,
        task_path
    ):

        with open(
            self.completed_file,
            "a"
        ) as f:

            f.write(
                f"{task_path}\n"
            )

    def reopen_tasks_for_goal(
        self,
        goal
    ):
        """
        Tier 1.5: clears this goal's tasks from tasks/completed.txt
        (rewriting it without their lines, same approach
        GoalManager._reopen_goal uses for goals/completed.txt), so
        next_task(goal) will return them again instead of reporting
        "nothing left to do."

        Used when the curriculum decides a skill needs another round
        of practice even though its lesson already succeeded once --
        see GoalManager.ensure_curriculum_goal for why that's now a
        normal, expected case rather than an error.

        Note this does NOT delete or rewrite the task .txt files
        themselves, only their completion record -- the same task
        prompt (e.g. "Create open_file.py that prints opened") gets
        attempted again, which is fine since StudentLM's attempt is
        randomized per call rather than memoized.
        """

        tasks_to_reopen = {
            str(task) for task in self.tasks_for_goal(goal)
        }

        if not tasks_to_reopen:
            return

        completed = self.completed_tasks()
        remaining = completed - tasks_to_reopen

        with open(self.completed_file, "w") as f:
            for task in sorted(remaining):
                f.write(f"{task}\n")