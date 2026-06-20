"""
Phase 1 of the keypress-level student (see the design note this came
from): a student generating a single keypress at a time, with no
knowledge of anything except what's on screen and what it's trying to
do.

THE INFORMATION-HIDING RULE THIS FILE EXISTS TO ENFORCE:

    StudentQwen should NOT know about TerminalWorld.
    StudentQwen should NOT know about MotorCortex.
    StudentQwen should only know about:
      - the screen
      - its goal

Concretely: this module imports nothing from terminal_world.py or
motor_cortex.py, and StudentQwen.think() never receives a process
handle, a file path, a pty, or anything else that would let it reach
outside the (screen, goal) pair it's given. llms/qwen_model.py (the
real model client) is the one thing this file does import -- it's
still just (screen, goal) -> {"thought", "key"}, the same shape as the
stub, so the boundary holds.

This is the same shape as the StudentLM seam in student_lm.py (mastery
in, code attempt out) but one level lower: instead of "attempt a whole
file," it's "decide the next single keystroke given what's currently
visible." That's deliberate -- a terminal-driving student can't see
the result of a command until after pressing Enter, so it has to
operate keystroke-by-keystroke and re-observe the screen each time,
the same way a person learning a CLI does. One real Ollama call per
keystroke, not one call per command -- see qwen_model.py.
"""

import random

from llms.qwen_model import QwenModel, QwenModelError


# THE SEAM: nothing in StudentQwen currently calls a real model. A real
# implementation would call out to an actual Qwen (or other) model
# here, prompted with something like:
#
#     Goal: {goal}
#     Screen:
#     {screen}
#     {mentor_message or ""}
#     What single key do you press next? Respond with your reasoning
#     and exactly one key.
#
# and parse the response into {"thought": ..., "key": ...}. Everything
# in this file other than that one call is plumbing (deciding what's
# "on screen", picking a plausible next key for the stub) that a real
# model wouldn't need -- it would just read the prompt and answer.
class StudentQwen:
    """
    Keypress-level student. Tries a real model (QwenModel, talking to
    Ollama -- see llms/qwen_model.py) first; falls back to the
    original stub pattern-matcher (_stub_think) if the model can't be
    reached, same fallback shape as student_lm.StudentLM falling back
    to its mastery-weighted coin flip when no code-generation model is
    available.

    The stub "thinks" by recognizing a few extremely simple terminal
    patterns (an empty prompt, a partially-typed command it knows the
    next letter of) well enough to demonstrate the keystroke-by-
    keystroke loop the design note describes (typing "ls" one letter
    at a time, then Enter) when no real model is reachable -- not
    because it understands the terminal, but because the loop itself
    needs *something* plausible to drive it. A real model's
    QwenModel.generate() replaces all of this guessing with one
    prompt/parse round-trip per keystroke.
    """

    # Keystroke-by-keystroke target command for the stub's one
    # demonstrated scenario (see _stub_think). Only used by the stub
    # fallback -- a real model has no equivalent of this, it decides
    # character-by-character from the prompt alone.
    _DEMO_COMMAND = "ls"

    def __init__(self, rng=None, model=None):
        self._rng = rng or random.Random()
        self.model = model if model is not None else QwenModel()

    def think(
        self,
        screen,
        goal,
        skills=None,
        mentor_message=None,
    ):
        """
        screen: plain text of what's currently visible (e.g. "$ l").
        goal: plain text of what the student is trying to accomplish
            (e.g. "List files"). Not a file path, not a goal object --
            just the same kind of string curriculum.py already
            produces for the file-writing student.
        skills: optional mastery info (e.g. a dict from
            SkillManager.mastery_map()), passed straight into the real
            model's prompt; the stub fallback ignores it.
        mentor_message: optional rendered text from
            MentorAnalyzer.to_message(), passed straight into the real
            model's prompt; the stub fallback ignores it.

        Returns {"thought": str, "key": str} -- never a multi-key
        string, never a command, never code. "key" is meant to be fed
        directly to something like MotorCortex.press(key), one
        keystroke per think() call. Guaranteed to be exactly one
        character or a recognized special key ("ENTER"/"BACKSPACE")
        whether it came from the real model (QwenModel._extract_key
        normalizes this) or the stub.
        """
        try:
            return self.model.generate(
                screen, goal, skills=skills, mentor_message=mentor_message
            )
        except QwenModelError:
            thought, key = self._stub_think(screen, goal)
            return {"thought": thought, "key": key}

    def _stub_think(self, screen, goal):
        """
        All of the stub's "reasoning" lives here, kept separate from
        think() so the public interface (and its docstring promise
        about what StudentQwen does/doesn't know) stays the obvious
        place to look when swapping in a real model -- replace this
        method's body with a model call; think() itself shouldn't need
        to change.
        """
        typed = self._typed_so_far(screen)

        if typed == self._DEMO_COMMAND:
            return (
                f"I've typed '{self._DEMO_COMMAND}', time to run it.",
                "ENTER",
            )

        if self._DEMO_COMMAND.startswith(typed):
            next_char = self._DEMO_COMMAND[len(typed)]
            if typed == "":
                thought = f"I should try {self._DEMO_COMMAND}"
            else:
                thought = "Continue command"
            return thought, next_char

        # Screen doesn't match the one demo pattern this stub knows --
        # a real model would still produce *something* plausible here;
        # the stub just admits it's guessing rather than pretending to
        # have a general strategy it doesn't have.
        return (
            "Not sure what to do here yet.",
            self._rng.choice(list(self._DEMO_COMMAND)),
        )

    def _typed_so_far(self, screen):
        """
        Best-effort: looks at the last line of the screen and strips
        the longest leading run of common prompt characters ($, #, %,
        >) plus surrounding whitespace, treating whatever's left as
        "typed so far" on the current line.

        Originally this only recognized "$" specifically (matching
        SimulatedTerminalWorld's PROMPT), which silently broke against
        a real shell: PtyTerminalWorld spawns whatever shell is
        actually present, and a root shell's default prompt is "# ",
        not "$ " -- "$" not in screen was always true, so this always
        returned "" and the stub kept re-pressing "l" forever instead
        of noticing "l" was already typed. Checking a small set of
        common prompt characters instead of one hardcoded one fixes
        that without needing to know the exact shell/PS1 in advance.

        Still best-effort, not real terminal parsing -- a real model
        wouldn't need this step at all since it can just read the raw
        screen text itself and doesn't need a "typed so far" concept
        extracted for it.
        """
        last_line = screen.splitlines()[-1] if screen else ""

        prompt_chars = "$#%>"
        i = 0
        while i < len(last_line) and last_line[i] in prompt_chars:
            i += 1

        return last_line[i:].strip()
