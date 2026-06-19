class Planner:

    def generate_tasks(
        self,
        goal
    ):

        tasks = []

        if goal == "Learn Python":

            tasks.append(
                "Create hello.py that prints hello"
            )

            tasks.append(
                "Create cat.py that prints meow"
            )

        if goal == "Learn Testing":
            tasks.append(
                "Create test.py that prints testing"
            )

        if goal == "Learn Automation":
            tasks.append(
                "Create automate.py that prints automated"
            )

        if goal == "Learn Generic Coding":
            tasks.append(
                "Create fox.py that prints floof"
            )

        return tasks

    def goal_completed(
        self,
        goal
    ):

        try:

            with open(
                "goals/completed.txt"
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

        with open(
            "goals/completed.txt",
            "a"
        ) as f:

            f.write(
                f"{goal}\n"
            )