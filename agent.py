import time
import sys
import subprocess
from pathlib import Path
from thoughts import Thoughts
from curriculum import Curriculum
from goal_manager import GoalManager
from task_manager import TaskManager
from reflection import Reflection
from memory import Memory
from skill_manager import SkillManager
from mentor_analyzer import MentorAnalyzer
from config import RUN_PY

# run.py lives next to this file (the code directory), which may be
# different from the current working directory (the state directory,
# e.g. /app/state in Docker). Resolve it explicitly so this works
# regardless of where the process is launched from.


print()
print("OMNI ONLINE")
print()

thoughts = Thoughts()
goal_manager = GoalManager()
manager = TaskManager()
reflection = Reflection()
memory = Memory()
skill_manager = SkillManager()
curriculum = Curriculum(skill_manager)
mentor_analyzer = MentorAnalyzer(skill_manager)

while True:

    print("=" * 40)

    goal_manager.reconcile_goals(manager)

    # Tier 1: pull the next lesson from the curriculum engine (weakest
    # tracked skill) if nothing is currently queued. run.py also calls
    # this, but doing it here too means the THOUGHT/REFLECTION printout
    # below reflects the goal that's about to actually run.
    goal_manager.ensure_curriculum_goal(curriculum, task_manager=manager)

    goal = (
        goal_manager.current_goal()
    )

    if goal is None:
        print()
        print("No goals remaining. OMNI idle.")
        time.sleep(5)
        continue

    goal_completed = (
        curriculum.goal_completed(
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

    reflection_text = (
        reflection.reflect(
            memory.recent()
        )
    )
    print()
    print("REFLECTION:")
    print(
        reflection_text
    )
    reflection.remember_reflection(
        reflection_text
    )

    # Tier 1.5 (now the organism's single mentor brain --
    # capability_monitor.CapabilityMonitor has been retired, see its
    # module docstring): full skill-aware diagnosis over the complete
    # attempt history, not just a window of recent memory strings.
    top_problem = mentor_analyzer.top_problem(domain="coding")
    if top_problem:
        print()
        print("MENTOR ANALYSIS:")
        print(f"  problem:        {top_problem['problem']}")
        print(f"  cause:          {top_problem['cause']}")
        print(f"  confidence:     {top_problem['confidence']}")
        print(f"  recommendation: {top_problem['recommendation']}")
        print(
            f"  ({top_problem['successes']}/{top_problem['attempts']} "
            f"successes, mastery {top_problem['mastery']})"
        )

    # Tier 1: print live mastery, including any domains other
    # subsystems (e.g. vision) have written into the same skill log.
    print()
    print("SKILLS:")
    for line in skill_manager.summary():
        print(f"  {line}")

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
            sys.executable,
            str(RUN_PY)
        ]
    )
    if result.returncode != 0:
        memory.remember(
            f"Run failed: {result.returncode}"
        )

    print()

    print(
        "Cycle complete."
    )

    print(
        "Sleeping 5 seconds..."
    )

    time.sleep(5)
