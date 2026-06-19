from pathlib import Path


class GoalManager:

    def next_goal(
        self
    ):

        completed = set()

        completed_file = Path(
            "goals/completed.txt"
        )

        if completed_file.exists():

            completed = set(
                completed_file
                .read_text()
                .splitlines()
            )

        goals = sorted(
            Path(
                "goals"
            ).glob(
                "goal_*.txt"
            )
        )

        for goal_file in goals:

            goal = (
                goal_file
                .read_text()
                .strip()
            )

            if goal not in completed:

                return goal

        return None

    def current_goal(
        self
    ):
        return self.next_goal()

