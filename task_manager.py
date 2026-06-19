from pathlib import Path


class TaskManager:

    def __init__(self):

        self.tasks_dir = Path(
            "tasks"
        )

        self.completed_file = Path(
            "completed.txt"
        )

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

    def next_task(self):

        completed = self.completed_tasks()

        tasks = sorted(
            self.tasks_dir.glob(
                "*.txt"
            )
        )

        for task in tasks:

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