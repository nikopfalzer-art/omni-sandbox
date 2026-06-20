import json
import time
from state_utils import ensure_file_path
from config import (
    SKILLS_FILE,
    SKILL_TREE,
    MASTERY_SUCCESS_STEP,
    MASTERY_FAILURE_STEP,
    MASTERY_EMA_ALPHA,
    MASTERY_TARGET,
)


class SkillManager:
    """
    Tracks mastery (0.0-1.0) per skill as an append-only JSONL log,
    mirroring how Memory and Reflection persist state. Mastery is not
    stored directly -- it's recomputed from the event history each time,
    so the log is the single source of truth and nothing can drift out
    of sync with it.

    A "skill" is any dotted string, e.g. "coding.write_file" or
    "vision.digital_text". Domains are just a naming convention; nothing
    here is coding-specific, which is what lets run_vision_task.py write
    into the same file/format that the curriculum engine reads.
    """

    def __init__(self, path=SKILLS_FILE):
        self.path = ensure_file_path(path)
        if not self.path.exists():
            self.path.touch()

    def _events(self):
        if not self.path.exists():
            return []

        events = []
        for line in self.path.read_text().splitlines():
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return events

    def record(self, skill, success, source="coding"):
        """
        Append a pass/fail observation for a skill. Used by run.py after
        every task attempt.
        """
        record = {
            "ts": time.time(),
            "skill": skill,
            "success": bool(success),
            "source": source,
        }
        with open(self.path, "a") as f:
            f.write(json.dumps(record) + "\n")
        return record

    def record_mastery(self, skill, mastery, source="vision"):
        """
        Append a direct mastery reading rather than a pass/fail event.
        Used by subsystems that already produce a continuous accuracy
        number (e.g. vision benchmark accuracy) instead of discrete
        task outcomes.
        """
        mastery = max(0.0, min(1.0, mastery))
        record = {
            "ts": time.time(),
            "skill": skill,
            "mastery": mastery,
            "source": source,
        }
        with open(self.path, "a") as f:
            f.write(json.dumps(record) + "\n")
        return record

    def mastery_map(self):
        """
        Replays the event log into a {skill: mastery} dict.

        Two kinds of events are folded in:
          - {"skill", "success"}: nudges mastery up/down by a fixed step
          - {"skill", "mastery"}: an EMA blend toward a directly-observed
            mastery value (e.g. benchmark accuracy)

        Every known skill in SKILL_TREE is included (defaulting to 0.0)
        even if it has no events yet, so the curriculum can always find
        a weakest skill to practice.
        """
        scores = {skill: 0.0 for skill in SKILL_TREE}

        for event in self._events():
            skill = event.get("skill")
            if not skill:
                continue

            current = scores.get(skill, 0.0)

            if "mastery" in event:
                observed = event["mastery"]
                scores[skill] = (
                    current * (1 - MASTERY_EMA_ALPHA)
                    + observed * MASTERY_EMA_ALPHA
                )
            elif "success" in event:
                if event["success"]:
                    scores[skill] = min(
                        1.0, current + MASTERY_SUCCESS_STEP
                    )
                else:
                    scores[skill] = max(
                        0.0, current - MASTERY_FAILURE_STEP
                    )

        return scores

    def mastery_for(self, skill):
        return self.mastery_map().get(skill, 0.0)

    def diagnostics_map(self):
        """
        Replays the same event log as mastery_map(), but tallies raw
        counts instead of a blended score:

          {
            "coding.read_file": {
              "attempts": 27, "successes": 5, "failures": 22
            },
            ...
          }

        Only counts discrete {"skill", "success"} events (the kind
        run.py records). Direct-mastery events ({"skill", "mastery"},
        e.g. vision benchmark readings) aren't "attempts" in the same
        sense -- a benchmark run isn't pass/fail -- so they're excluded
        here and tracked via mastery_map()'s EMA instead. A skill that
        has only ever received mastery events will show up with
        attempts=0, which Tier 1.5's MentorAnalyzer treats as "no
        diagnostic signal yet" rather than as a failure pattern.
        """
        counts = {
            skill: {"attempts": 0, "successes": 0, "failures": 0}
            for skill in SKILL_TREE
        }

        for event in self._events():
            skill = event.get("skill")
            if not skill or "success" not in event:
                continue

            entry = counts.setdefault(
                skill, {"attempts": 0, "successes": 0, "failures": 0}
            )
            entry["attempts"] += 1
            if event["success"]:
                entry["successes"] += 1
            else:
                entry["failures"] += 1

        return counts

    def diagnostics_for(self, skill):
        return self.diagnostics_map().get(
            skill, {"attempts": 0, "successes": 0, "failures": 0}
        )

    def diagnostics(self):
        """
        Combined view the mentor reasons over: mastery plus the raw
        counts behind it, per skill. This is the structure the design
        note asks for --

          {
            "skill": "coding.read_file",
            "attempts": 27,
            "successes": 5,
            "failures": 22,
            "mastery": 0.15
          }

        -- as a list, one entry per skill that has either a mastery
        score or diagnostic counts (i.e. every skill in SKILL_TREE,
        plus any extra-domain skill like "vision.digital_text" that's
        shown up in the log).
        """
        mastery = self.mastery_map()
        counts = self.diagnostics_map()

        skills = set(mastery) | set(counts)

        report = []
        for skill in sorted(skills):
            entry = counts.get(
                skill, {"attempts": 0, "successes": 0, "failures": 0}
            )
            report.append({
                "skill": skill,
                "attempts": entry["attempts"],
                "successes": entry["successes"],
                "failures": entry["failures"],
                "mastery": mastery.get(skill, 0.0),
            })

        return report

    def weakest_skill(self, domain=None):
        """
        Returns the (skill, mastery) pair with the lowest mastery,
        below MASTERY_TARGET. Optionally restricted to a domain prefix
        like "coding" or "vision". Returns None if everything tracked
        is already at/above target.
        """
        scores = self.mastery_map()

        if domain:
            scores = {
                skill: score
                for skill, score in scores.items()
                if skill.startswith(f"{domain}.")
            }

        below_target = {
            skill: score
            for skill, score in scores.items()
            if score < MASTERY_TARGET
        }

        if not below_target:
            return None

        weakest = min(below_target.items(), key=lambda kv: kv[1])
        return weakest

    def all_mastered(self, domain=None):
        return self.weakest_skill(domain=domain) is None

    def summary(self):
        """Human-readable mastery table, e.g. for printing in agent.py."""
        scores = self.mastery_map()
        lines = []
        for skill in sorted(scores):
            lines.append(f"{skill}: {scores[skill]:.2f}")
        return lines
