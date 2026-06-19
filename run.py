from pathlib import Path
from task_manager import TaskManager
from memory import Memory
from sandbox import run_test
from planner import Planner
from goal_manager import GoalManager
from code_skill import CodeSkill
from skills import (
    HelloSkill,
    CatSkill,
    TestSkill,
    AutomationSkill
)

memory = Memory()

skills = [
    CodeSkill(),
    HelloSkill(),
    CatSkill(),
    TestSkill(),
    AutomationSkill()
]

manager = TaskManager()
planner = Planner()
goal_manager = GoalManager()

goal = goal_manager.current_goal()
if goal is None:
    print(
        "No goals remaining."
    )
    raise SystemExit

task_file = manager.next_task()

if task_file is None:

    if planner.goal_completed(goal):
        print("Goal already completed.")
        raise SystemExit

    tasks = planner.generate_tasks(goal)

    for index, task_text in enumerate(
        tasks,
        start=1
    ):
        safe_goal = (
            goal.lower()
            .replace(" ", "_")
        )
        task_path = (
            f"tasks/{safe_goal}_{index:03d}.txt"
        )
        with open(task_path, "w") as f:
            f.write(task_text)

    print()
    print("Generated tasks from goal.")

    task_file = manager.next_task()

if task_file is None:
    print("No tasks available.")
    raise SystemExit

task = manager.read_task(task_file)
memory.remember(f"Task: {task}")

print("TASK:")
print(task)

test_file = None
if "hello.py" in task:
    test_file = "tests/test_001.py"
elif "cat.py" in task:
    test_file = "tests/test_002.py"
elif "test.py" in task:
    test_file = "tests/test_003.py"
elif "automate.py" in task:
    test_file = "tests/test_004.py"

action_taken = False
for skill in skills:
    if skill.can_handle(task):
        skill.execute(task)
        action_taken = True
        memory.remember(f"Used {skill.__class__.__name__}")
        print()
        print("ACTION:")
        print(skill.__class__.__name__)
        break

if test_file is None:
    success = True
else:
    success = run_test(test_file)

print()
print("RESULT")

if success:
    print("SUCCESS")
    manager.complete_task(task_file)
    memory.remember(f"Succeeded: {task}")
    remaining = manager.next_task()
    if remaining is None:
        planner.complete_goal(goal)
        print()
        print("GOAL COMPLETED")

print()
print("MEMORY:")
for event in memory.recent():
    print("-", event)
