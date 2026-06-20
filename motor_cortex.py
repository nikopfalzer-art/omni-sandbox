"""
Phase 2: wires StudentQwen to TerminalWorld.

    action = student.think(...)
    motor.press(action["key"])

This module is deliberately the *only* place that imports both
llms.student_qwen and terminal_world. StudentQwen never sees a World
object, and TerminalWorld never sees a student -- MotorCortex is the
seam between "decides what to do" and "actually does it", same
separation of concerns as run.py (decides what task to attempt) versus
student_lm.StudentLM (attempts it) versus sandbox.py (grades it).

This does not feed into skill_manager.py / curriculum.py yet -- the
file-writing student (StudentLM) and the keypress-level student
(StudentQwen) are two separate, not-yet-unified loops. Wiring the
keypress loop into the same mastery tracking (e.g. a "terminal.ls"
skill) is a reasonable next step but isn't done here; see the
"Open items" note in README_TIER1_TIER2.md's Tier 1.5 section.
"""

from llms.student_qwen import StudentQwen
from terminal_world import default_terminal_world


class MotorCortex:
    """
    Drives one cycle (or several) of: observe the screen, ask the
    student what key to press, press it, repeat.

    cycle() does exactly one think->press round, matching the design
    note's per-cycle worked example (one key per turn, screen re-read
    next time). run_until() is a convenience wrapper for driving
    several cycles in a row, e.g. in a test or a demo script -- nothing
    here requires it; agent.py-style loops are free to call cycle()
    directly once per outer iteration the same way run.py is invoked
    once per agent cycle today.
    """

    def __init__(self, student=None, world=None):
        self.student = student or StudentQwen()
        self.world = world or default_terminal_world()

    def cycle(self, goal, skills=None, mentor_message=None):
        """
        One full think -> press round. Returns the action dict
        StudentQwen produced (so a caller can log "thought"/"key")
        plus the resulting screen text, e.g.:

            {
                "thought": "I should try ls",
                "key": "l",
                "screen": "$ l",
            }
        """
        screen = self.world.screen

        action = self.student.think(
            screen,
            goal,
            skills=skills,
            mentor_message=mentor_message,
        )

        new_screen = self.world.press(action["key"])

        return {
            "thought": action["thought"],
            "key": action["key"],
            "screen": new_screen,
        }

    def run_until(self, goal, max_cycles=20, skills=None, mentor_message=None):
        """
        Convenience: repeatedly calls cycle() and collects the
        resulting screen after each, stopping early if the screen
        stops changing for two cycles in a row (a crude "nothing left
        to do" signal -- fine for the stub student, which has exactly
        one scripted scenario; a real model would need a better
        stopping condition, e.g. the student reporting it's done).
        """
        history = []
        last_screen = None
        stalled = 0

        for _ in range(max_cycles):
            result = self.cycle(
                goal, skills=skills, mentor_message=mentor_message
            )
            history.append(result)

            if result["screen"] == last_screen:
                stalled += 1
                if stalled >= 2:
                    break
            else:
                stalled = 0

            last_screen = result["screen"]

        return history
