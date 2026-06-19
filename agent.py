import time
import subprocess
from thoughts import Thoughts
from planner import Planner
from goal_manager import GoalManager


print()
print("OMNI ONLINE")
print()

thoughts = Thoughts()
planner = Planner()
goal_manager = GoalManager()

goal_path = (
    "goals/goal_001.txt"
)
with open(
    goal_path
) as f:
    goal = f.read().strip()

while True:

    print("=" * 40)

    goal_completed = (
        planner.goal_completed(
            goal
        )
    )
    thought = thoughts.think(
        goal_completed
    )
    print()
    print("THOUGHT:")
    print(
        thought
    )

    if goal_completed:
        next_goal = (
            goal_manager.next_goal()
        )
        print()
        print(
            "ACTION:"
        )
        if next_goal:
            print(
                f"Selected goal: {next_goal}"
            )
        else:
            print(
                "No goals remaining."
            )

    result = subprocess.run(
        [
            "python",
            "run.py"
        ]
    )

    print()

    print(
        "Cycle complete."
    )

    print(
        "Sleeping 5 seconds..."
    )

    time.sleep(5)