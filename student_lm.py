import random
from pathlib import Path
from config import WORKSPACE_DIR
from llms.student_model import StudentModel, StudentModelError


# Seam for a real model: StudentModel (llms/student_model.py) implements
#   generate(task_text, mastery, mentor_message=None, memories=None) -> str
# and is used directly below when available. If no model can be reached
# (no API key, network error, etc.), StudentLM falls back to the old
# stub coin-flip behavior rather than crashing the agent loop -- see
# _stub_attempt's docstring for why that fallback exists and what it's
# for.


class StudentLM:
    """
    Tier 1.5: replaces CodeSkill as the thing that actually executes a
    task. CodeSkill was "cheating" -- it parsed the task string
    ("Create X that prints Y") directly into the correct answer
    (print("Y")) with no possibility of being wrong. That makes mastery
    tracking meaningless: a skill that can never fail isn't being
    practiced, it's just being rubber-stamped.

    As of this revision, the model (when available) receives the RAW
    TASK TEXT, not a pre-parsed (filename, expected_output) pair --
    handing the model the expected answer's shape ahead of time was
    itself a smaller version of the same cheating CodeSkill did. The
    model has to read "Create open_file.py that prints opened" and
    figure out both the filename and what to print, the way a person
    would. StudentLM still parses the task internally (see _parse) to
    know which file to write to disk and what the grader should expect
    -- that parsing is plumbing around the attempt, not part of it, and
    is never shown to the model.

    Failure is now whatever the real model actually produces wrong
    (typos, wrong variable, misunderstanding the task) when a model is
    configured. The stub fallback (_stub_attempt) keeps the same
    mastery-weighted coin-flip behavior from the earlier revision, used
    only when no real model is reachable, so the rest of the system
    (run.py, tests) keeps working without requiring API credentials.

    mentor_message (rendered text from
    mentor_analyzer.MentorAnalyzer.to_message) and memories (recent
    plain-string events from memory.Memory.recent()) are both passed
    straight through into the model's prompt when a real model is in
    use -- see llms/student_model.py's StudentModel._build_prompt for
    exactly how. There is no longer a MENTOR_MESSAGE_BONUS-style
    probability nudge: a real model reads the mentor message as part
    of its prompt, so the mentor's influence is "better context", not
    "rigged odds". The stub fallback also doesn't use it -- it has no
    way to honestly act on a message it can't read, so it doesn't
    pretend to.
    """

    def __init__(self, skill_manager=None, rng=None, model=None):
        self.skill_manager = skill_manager
        self._rng = rng or random.Random()
        # Allow injecting a model (e.g. a test double, or a
        # differently-configured StudentModel) -- defaults to a real
        # StudentModel, which itself only actually calls out to the
        # API inside generate(), so constructing one here has no
        # side effects and costs nothing if it's never used.
        self.model = model if model is not None else StudentModel()

    def can_handle(self, task):
        return (
            "Create" in task
            and ".py" in task
            and "prints" in task
        )

    def _parse(self, task):
        """
        Plumbing only -- never shown to the model. Used to know which
        file to write the attempt to, and to compute expected_output
        for the grader (sandbox.run_output_check) and for the stub
        fallback's coin-flip behavior.
        """
        filename = None
        for word in task.split():
            if word.endswith(".py"):
                filename = word
                break

        if filename is None:
            return None, None

        _, _, output = task.partition("prints")
        return filename, output.strip()

    def _mastery_for_task(self, filename):
        """
        Looks up current mastery for whichever skill this filename
        corresponds to, by checking config.SKILL_TREE. Falls back to
        0.0 (assume unpracticed) if the file isn't a tracked skill or
        no skill_manager was given -- i.e. "be cautious, attempt can
        fail" is the safe default, not "assume mastery."
        """
        if self.skill_manager is None:
            return 0.0

        from config import SKILL_TREE

        for skill, spec in SKILL_TREE.items():
            if spec.get("filename") == filename:
                return self.skill_manager.mastery_for(skill)

        return 0.0

    def _stub_attempt(self, expected_output, mastery):
        """
        FALLBACK ONLY -- used when no real model is reachable (no API
        key configured, network/API error, etc.), so the rest of the
        system keeps working without requiring credentials. This is
        deliberately the same mastery-weighted coin-flip logic from
        the pre-model revision: a skill at mastery 0.0 fails most
        attempts, a skill at mastery 0.8+ rarely fails, with four
        varied wrong-attempt shapes so "still learning" looks
        different from "stuck on one mistake."

        Unlike the real model path, this never sees mentor_message or
        memories at all -- there's no language understanding here to
        act on them honestly, so rather than rig a probability bump
        for a message it can't read (the old MENTOR_MESSAGE_BONUS
        approach), it just doesn't pretend to use it.
        """
        success_chance = 0.15 + 0.8 * mastery  # 0.15 .. 0.95
        if self._rng.random() < success_chance:
            return f'print("{expected_output}")\n'

        return self._rng.choice([
            # Wrong string -- plausible "almost got it" mistake.
            f'print("{expected_output}_wip")\n',
            # Leftover debug print before the real line.
            f'print("DEBUG")\nprint("{expected_output}")\n',
            # Forgot the print entirely (just a bare expression).
            f'"{expected_output}"\n',
            # Syntax error -- unclosed string, a believable typo.
            f'print("{expected_output}\n',
        ])

    def _attempt_code(
        self,
        task,
        expected_output,
        mastery,
        mentor_message=None,
        memories=None,
    ):
        """
        THE ATTEMPT: tries the real model first, passing it the raw
        task text (never expected_output -- see class docstring) along
        with mastery, mentor_message, and memories so it can write
        whatever the model actually decides. Falls back to
        _stub_attempt only if the model can't be reached.
        """
        try:
            return self.model.generate(
                task,
                mastery,
                mentor_message=mentor_message,
                memories=memories,
            )
        except StudentModelError:
            return self._stub_attempt(expected_output, mastery)

    def execute(self, task, mentor_message=None, memories=None):
        filename, expected_output = self._parse(task)
        if filename is None:
            return None

        mastery = self._mastery_for_task(filename)
        code = self._attempt_code(
            task,
            expected_output,
            mastery,
            mentor_message=mentor_message,
            memories=memories,
        )

        Path(WORKSPACE_DIR / filename).write_text(code)

        return {
            "filename": filename,
            "expected_output": expected_output,
            "mastery_used": mastery,
        }
