from config import MASTERY_TARGET

# Below this many attempts, we don't have enough data to call a failure
# pattern "repeated failure" with any confidence -- it just looks like
# noise. This is exactly the 30-attempts vs 2-attempts distinction from
# the Tier 1.5 design note.
MIN_ATTEMPTS_FOR_PATTERN = 8

# When looking for a recent turnaround (failing overall, but doing
# better lately), this is how many of the most recent attempts count
# as "recent."
RECENT_WINDOW = 5

# These two lines are non-negotiable and appear on every rendered
# message verbatim, regardless of cause/recommendation. They are the
# textual form of the Tier 2 mentor-messaging rule (see DOCKER.md):
# the mentor observes and points, it never writes code. Keeping this
# as literal injected text (not just a docstring promise) means the
# constraint travels with the message itself into whatever consumes
# it -- StudentLM today, a real model prompt later.
MENTOR_GUARDRAIL = (
    "Do not provide code.\n"
    "Do not provide solutions."
)

_RECOMMENDATION_TEXT = {
    "introduce": "Try a {skill} task to get a baseline.",
    "practice": "Practice more {topic} tasks.",
    "continue": "Keep going -- stay on {skill}.",
}


def _topic_phrase(skill):
    """
    'coding.read_file' -> 'file-reading'. Best-effort, falls back to
    the raw leaf name if it doesn't recognize the suffix. This only
    affects message wording, never the structured report -- get it
    wrong and the worst case is slightly awkward phrasing, not a
    behavior change.
    """
    leaf = skill.split(".")[-1]
    phrases = {
        "open_file": "file-opening",
        "read_file": "file-reading",
        "write_file": "file-writing",
        "append_file": "file-appending",
        "parse_text": "text-parsing",
        "digital_text": "character recognition",
    }
    return phrases.get(leaf, leaf.replace("_", " "))


class MentorAnalyzer:
    """
    Tier 1.5: reasons over SkillManager.diagnostics() (attempts /
    successes / failures / mastery per skill) and produces structured
    analysis:

        {
            "problem": "coding.read_file",
            "cause": "repeated failure",
            "confidence": 0.92,
            "recommendation": "practice",
        }

    As of this revision, MentorAnalyzer is the organism's single
    mentor brain -- capability_monitor.CapabilityMonitor has been
    retired (see capability_monitor.py's module docstring) in favor of
    this richer, skill-aware analysis: it has the full attempt history
    per skill, not just a window of recent memory strings, and reasons
    about *why* a skill might be weak, not just *whether* it's failing.

    Per the design note: the output is a "recommendation", never a
    "solution". Nothing in this module ever produces code or tells the
    organism *how* to fix anything -- only what's wrong and how
    confident the read is. to_message() turns that structured report
    into the natural-language form that gets injected into
    StudentLM's prompt (see student_lm.py), with the
    "do not provide code" guardrail baked into the text itself.
    """

    def __init__(self, skill_manager):
        self.skill_manager = skill_manager

    def _classify(self, entry):
        """
        Given one diagnostics() entry, decide cause/confidence/
        recommendation. Returns None if the skill isn't a "problem"
        worth surfacing (already mastered, or no data yet).
        """
        attempts = entry["attempts"]
        successes = entry["successes"]
        failures = entry["failures"]
        mastery = entry["mastery"]

        if mastery >= MASTERY_TARGET:
            return None

        if attempts == 0:
            # Tracked (e.g. in SKILL_TREE) but never attempted, vs.
            # genuinely struggling -- these need different responses.
            return {
                "cause": "untested",
                "confidence": 1.0,
                "recommendation": "introduce",
            }

        failure_rate = failures / attempts

        if attempts < MIN_ATTEMPTS_FOR_PATTERN:
            # Too little data to call this "repeated failure" --
            # could easily be noise. Recommend more practice, but say
            # so with appropriately low confidence rather than
            # overclaiming a pattern from 2 data points.
            confidence = round(0.3 + 0.4 * min(failure_rate, 1.0), 2)
            return {
                "cause": "insufficient data",
                "confidence": confidence,
                "recommendation": "practice",
            }

        if failure_rate < 0.3:
            # Mostly succeeding, just hasn't crossed the mastery
            # threshold yet -- this is normal progress, not a problem.
            return {
                "cause": "in progress",
                "confidence": round(1.0 - failure_rate, 2),
                "recommendation": "continue",
            }

        # Enough attempts, and failing often. Check whether the most
        # recent attempts are trending better than the lifetime rate --
        # that changes the story from "stuck" to "improving."
        recent = entry.get("recent_successes")
        if recent is not None and len(recent) >= 3:
            recent_failure_rate = 1 - (sum(recent) / len(recent))
            if recent_failure_rate < failure_rate - 0.2:
                confidence = round(0.5 + 0.3 * failure_rate, 2)
                return {
                    "cause": "recovering",
                    "confidence": confidence,
                    "recommendation": "continue",
                }

        # High attempts, high failure rate, no recent improvement:
        # this is the "stuck" case the design note is most interested
        # in. Confidence scales with both how lopsided the failure
        # rate is and how much data backs it up.
        data_weight = min(attempts / (MIN_ATTEMPTS_FOR_PATTERN * 3), 1.0)
        confidence = round(
            min(0.5 + 0.5 * failure_rate, 1.0) * (0.6 + 0.4 * data_weight),
            2,
        )
        return {
            "cause": "repeated failure",
            "confidence": confidence,
            "recommendation": "practice",
        }

    def _recent_outcomes(self, skill, limit=RECENT_WINDOW):
        """
        Pulls the most recent `limit` success/fail booleans for a skill
        straight from the event log, so _classify can check for a
        recent turnaround. Lives here rather than in SkillManager since
        it's mentor-specific reasoning, not a general skill-tracking
        primitive.
        """
        events = [
            e
            for e in self.skill_manager._events()
            if e.get("skill") == skill and "success" in e
        ]
        events.sort(key=lambda e: e.get("ts", 0))
        return [e["success"] for e in events[-limit:]]

    def analyze(self, domain=None):
        """
        Returns a list of problem reports (skill, cause, confidence,
        recommendation), one per skill that isn't already mastered,
        sorted with the most concerning (lowest mastery, then highest
        confidence) first. Skills above MASTERY_TARGET are omitted
        entirely -- they're not problems.
        """
        reports = []

        for entry in self.skill_manager.diagnostics():
            skill = entry["skill"]

            if domain and not skill.startswith(f"{domain}."):
                continue

            entry = dict(entry)
            entry["recent_successes"] = self._recent_outcomes(skill)

            classification = self._classify(entry)
            if classification is None:
                continue

            reports.append({
                "problem": skill,
                "cause": classification["cause"],
                "confidence": classification["confidence"],
                "recommendation": classification["recommendation"],
                "attempts": entry["attempts"],
                "successes": entry["successes"],
                "failures": entry["failures"],
                "mastery": round(entry["mastery"], 3),
            })

        reports.sort(key=lambda r: (r["mastery"], -r["confidence"]))
        return reports

    def top_problem(self, domain=None):
        """Convenience: the single most pressing problem, or None."""
        reports = self.analyze(domain=domain)
        return reports[0] if reports else None

    def to_message(self, report):
        """
        Converts one structured report (from analyze()/top_problem())
        into the natural-language mentor message meant to be injected
        into a student's prompt, e.g.:

            MENTOR:

            You are struggling with coding.read_file.

            You have failed 19 of 24 attempts.

            Recommendation:
            Practice more file-reading tasks.

            Do not provide code.
            Do not provide solutions.

        The wording branches on `cause` (struggling / no data yet /
        going well / improving), but the structure and the final two
        guardrail lines are always the same. This is purely a
        presentation step over the existing report -- it adds no new
        judgment, so anything that already trusted analyze()'s
        cause/confidence/recommendation is unaffected by adding this.
        """
        skill = report["problem"]
        cause = report["cause"]
        attempts = report["attempts"]
        successes = report["successes"]
        failures = report["failures"]
        recommendation = report["recommendation"]
        topic = _topic_phrase(skill)

        if cause == "untested":
            situation = f"You have not attempted {skill} yet."
        elif cause == "insufficient data":
            situation = (
                f"You have only tried {skill} {attempts} "
                f"time{'s' if attempts != 1 else ''} so far "
                f"({successes} succeeded)."
            )
        elif cause == "in progress":
            situation = (
                f"You are making progress on {skill} "
                f"({successes} of {attempts} succeeded)."
            )
        elif cause == "recovering":
            situation = (
                f"You struggled with {skill} early on, but your most "
                f"recent attempts have gone better "
                f"({successes} of {attempts} succeeded overall)."
            )
        else:  # "repeated failure"
            situation = (
                f"You are struggling with {skill}.\n\n"
                f"You have failed {failures} of {attempts} attempts."
            )

        rec_template = _RECOMMENDATION_TEXT.get(
            recommendation, "Keep practicing {skill}."
        )
        rec_text = rec_template.format(skill=skill, topic=topic)

        return (
            "MENTOR:\n\n"
            f"{situation}\n\n"
            "Recommendation:\n"
            f"{rec_text}\n\n"
            f"{MENTOR_GUARDRAIL}"
        )

    def top_message(self, domain=None):
        """
        Convenience: the rendered mentor message for the single most
        pressing problem, or None if nothing qualifies (e.g. every
        tracked skill in `domain` is already mastered).
        """
        problem = self.top_problem(domain=domain)
        if problem is None:
            return None
        return self.to_message(problem)
