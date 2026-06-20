import json
import time
from state_utils import ensure_file_path
from config import REFLECTIONS_FILE


class Reflection:

    def reflect(
        self,
        memories
    ):

        successes = 0
        for memory in memories:
            if "Succeeded" in memory:
                successes += 1

        if successes >= 3:
            return (
                "I have completed several coding tasks successfully."
            )

        if successes >= 1:
            return (
                "I have begun solving coding tasks."
            )

        return (
            "I am still learning about the world."
        )

    # Note: goal suggestion used to live here as a hardcoded
    # "3 successes -> Learn Multi-File Programs" rule. That's now
    # superseded by curriculum.Curriculum + skill_manager.SkillManager,
    # which derive the next goal from actual per-skill mastery instead
    # of a global success counter. See GoalManager.ensure_curriculum_goal.

    def remember_reflection(
        self,
        reflection_text
    ):
        record = {
            "ts": time.time(),
            "reflection": reflection_text
        }
        path = ensure_file_path(REFLECTIONS_FILE)
        with open(
            path,
            "a"
        ) as f:
            f.write(
                json.dumps(record)
                + "\n"
            )
