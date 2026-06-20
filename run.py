from task_manager import TaskManager
from memory import Memory
from sandbox import run_test, run_output_check
from curriculum import Curriculum, skill_for_goal
from goal_manager import GoalManager
from skill_manager import SkillManager
from mentor_analyzer import MentorAnalyzer
from student_lm import StudentLM
from config import TESTS_DIR, TASKS_DIR, SKILL_TREE

# tests/ ships alongside this file as static code (fixtures), and may
# live in a different directory than the current working directory
# (e.g. /app vs /app/state under Docker). Resolve it explicitly so this works
# regardless of where the process is launched from.

memory = Memory()
skill_manager = SkillManager()

# Tier 1.5: StudentLM replaces CodeSkill. Unlike CodeSkill, it can
# genuinely get a task wrong -- see student_lm.py for why that matters
# for mastery tracking to mean anything. It needs skill_manager so its
# attempt-success-chance can scale with how much this skill has already
# been practiced.
skills = [
    StudentLM(skill_manager=skill_manager),
]

manager = TaskManager()
curriculum = Curriculum(skill_manager)
goal_manager = GoalManager()
mentor_analyzer = MentorAnalyzer(skill_manager)

# Tier 1: if there's no pending goal, ask the curriculum engine (driven
# by skill mastery, not a static task list) what to practice next.
goal_manager.ensure_curriculum_goal(curriculum, task_manager=manager)

goal = goal_manager.current_goal()
if goal is None:
    print(
        "No goals remaining."
    )
    raise SystemExit

task_file = manager.next_task(goal)

if task_file is None:

    if manager.goal_tasks_complete(goal):
        curriculum.complete_goal(goal)
        print("Goal already completed.")
        raise SystemExit

    if curriculum.goal_completed(goal):
        print("Goal already completed.")
        raise SystemExit

    tasks = curriculum.generate_tasks(goal)

    for index, task_text in enumerate(
        tasks,
        start=1
    ):
        # Use TaskManager's own sanitizer so this always matches what
        # next_task(goal) looks for -- no risk of the two drifting apart.
        prefix = manager.goal_prefix(goal)
        task_path = (
            TASKS_DIR / f"{prefix}{index:03d}.txt"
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

# Tier 1.5: feed this attempt's outcome back into mastery tracking for
# the skill the current goal represents (goals are named "Practice:
# <skill>"). Computed here (rather than down by RESULT, where it used
# to live) because the mentor message needs it before StudentLM runs.
tracked_skill = skill_for_goal(goal)

# Tier 1.5, second pass: ask the single mentor brain (MentorAnalyzer --
# capability_monitor.CapabilityMonitor is retired) about the specific
# skill this task is practicing, and render it into the natural-
# language message described in the design note, then hand it to
# StudentLM the same way a real prompt eventually would. Deliberately
# scoped to tracked_skill rather than mentor_analyzer.top_message()'s
# global weakest-skill report -- those can differ (e.g. some other
# skill might be in worse shape overall), and the mentor commenting on
# a task other than the one actually being attempted wouldn't make
# sense. This is the actual behavior change from "mentor prints
# analysis to a log" to "mentor influences the student" -- see
# mentor_analyzer.MentorAnalyzer.to_message and student_lm.StudentLM's
# docstring for how StudentLM uses (and doesn't overuse) it.
mentor_message = None
if tracked_skill:
    for report in mentor_analyzer.analyze(domain="coding"):
        if report["problem"] == tracked_skill:
            mentor_message = mentor_analyzer.to_message(report)
            break

if mentor_message:
    print()
    print(mentor_message)

# Tier 1.5: grade generically from config.SKILL_TREE (filename ->
# expected output) wherever possible, since that's the single source
# of truth StudentLM is also working from -- no separate fixture file
# needed, and no risk of the two drifting apart the way the old
# hardcoded if/elif chain could (it was missing five of the ten
# SKILL_TREE entries added in Tier 1, which silently auto-passed any
# task for those skills regardless of what was actually written).
task_filename = None
for word in task.split():
    if word.endswith(".py"):
        task_filename = word
        break

skill_spec = None
if task_filename:
    for spec in SKILL_TREE.values():
        if spec["filename"] == task_filename:
            skill_spec = spec
            break

test_file = None
if skill_spec is None:
    # Fallback for any task that isn't curriculum/SKILL_TREE-driven
    # (e.g. a goal added by hand outside the normal flow). Kept for
    # backward compatibility; new curriculum-generated tasks never
    # hit this branch.
    if "hello.py" in task:
        test_file = TESTS_DIR / "test_001.py"
    elif "cat.py" in task:
        test_file = TESTS_DIR / "test_002.py"
    elif "test.py" in task:
        test_file = TESTS_DIR / "test_003.py"
    elif "automate.py" in task:
        test_file = TESTS_DIR / "test_004.py"
    elif "alpha.py" in task:
        test_file = TESTS_DIR / "test_005.py"
    elif "beta.py" in task:
        test_file = TESTS_DIR / "test_006.py"

action_taken = False
for skill in skills:
    if skill.can_handle(task):
        skill.execute(
            task,
            mentor_message=mentor_message,
            memories=memory.recent(),
        )
        action_taken = True
        memory.remember(f"Used {skill.__class__.__name__}")
        print()
        print("ACTION:")
        print(skill.__class__.__name__)
        break

if skill_spec is not None:
    success = run_output_check(
        skill_spec["filename"],
        skill_spec["output"],
    )
elif test_file is None:
    success = True
else:
    success = run_test(test_file)

print()
print("RESULT")

if success:
    print("SUCCESS")
    manager.complete_task(task_file)
    memory.remember(f"Succeeded: {task}")
    if tracked_skill:
        skill_manager.record(tracked_skill, success=True)
    remaining = manager.next_task(goal)
    if remaining is None:
        curriculum.complete_goal(goal)
        print()
        print("GOAL COMPLETED")
else:
    print("FAILURE")
    memory.remember(f"Failed: {task}")
    if tracked_skill:
        skill_manager.record(tracked_skill, success=False)

if tracked_skill:
    print()
    print("SKILL:")
    print(f"{tracked_skill}: {skill_manager.mastery_for(tracked_skill):.2f}")

print()
print("MEMORY:")
for event in memory.recent():
    print("-", event)
