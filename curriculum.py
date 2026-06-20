from config import GOALS_DIR, GOALS_COMPLETED_FILE, SKILL_TREE

TASK_PROMPT = "Create {filename} that prints {output}"

# Goal text is derived from the skill name so goal_manager/task_manager
# (which key off goal text for file naming) keep working unmodified.
GOAL_PREFIX = "Practice"


def goal_for_skill(skill):
    return f"{GOAL_PREFIX}: {skill}"


def skill_for_goal(goal):
    """Inverse of goal_for_skill. Returns None if goal isn't curriculum-shaped."""
    prefix = f"{GOAL_PREFIX}: "
    if not goal.startswith(prefix):
        return None
    return goal[len(prefix):]


def _task_prompt(filename, output):
    return TASK_PROMPT.format(filename=filename, output=output)


class Curriculum:
    """
    Tier 1 curriculum engine. Replaces the static GOAL_TASKS table in the
    old Planner: instead of a fixed list of goals to walk through, this
    asks the SkillManager which tracked skill has the lowest mastery and
    turns that single skill into a goal + one task.

    The "lesson" is intentionally one skill -> one task for now, matching
    the design note's example curriculum (one lesson per skill). Multi-task
    lessons (e.g. "read 10 text files") can be layered on later by varying
    repetition count per mastery level without changing this interface.
    """

    def __init__(self, skill_manager):
        self.skill_manager = skill_manager

    def next_lesson(self, domain="coding"):
        """
        Returns (goal_text, [task_prompts]) for the weakest skill in the
        given domain, or None if every tracked skill is already mastered.
        """
        weakest = self.skill_manager.weakest_skill(domain=domain)
        if weakest is None:
            return None

        skill, mastery = weakest
        spec = SKILL_TREE.get(skill)
        if spec is None:
            # Skill is tracked (e.g. by vision) but has no coding task
            # template -- nothing for the Tier-0 executor to do with it.
            return None

        goal_text = goal_for_skill(skill)
        task_text = _task_prompt(spec["filename"], spec["output"])
        return goal_text, [task_text]

    def generate_tasks(self, goal):
        """
        Kept for interface-compatibility with the old Planner: given a
        goal that was already selected/written to disk, regenerate its
        task prompts. Looks the skill back up from the goal text.
        """
        skill = skill_for_goal(goal)
        if skill is None:
            return []

        spec = SKILL_TREE.get(skill)
        if spec is None:
            return []

        return [_task_prompt(spec["filename"], spec["output"])]

    def goal_completed(self, goal):
        try:
            with open(GOALS_COMPLETED_FILE) as f:
                completed = f.read().splitlines()
        except FileNotFoundError:
            return False

        return goal in completed

    def complete_goal(self, goal):
        GOALS_DIR.mkdir(parents=True, exist_ok=True)
        with open(GOALS_COMPLETED_FILE, "a") as f:
            f.write(f"{goal}\n")
