#!/usr/bin/env python3
"""
Exercises the Phase 1/2 keypress-level student loop:
StudentQwen (decides a key) -> MotorCortex (wiring) -> TerminalWorld
(applies it). Matches the style of test_eyes.py / test_vision_units.py
elsewhere in this repo -- a runnable script, not a pytest suite.

This is intentionally testing the *stub* student's one scripted
scenario (typing "ls" one keystroke at a time, matching the design
note's worked example) plus a couple of structural guarantees
(information hiding, single-keystroke contract) that should keep
holding once a real model replaces the stub behind StudentQwen.think().
"""

from llms.student_qwen import StudentQwen
from terminal_world import SimulatedTerminalWorld
from motor_cortex import MotorCortex


def test_single_cycle_matches_worked_example():
    """
    Reproduces the design note's example exactly:

        Goal: List files
        Screen: $
        Qwen: "I should try ls"  -> key: l
        Screen: $ l
        Qwen: continue command   -> key: s
        Screen: $ ls
        Qwen: execute            -> key: ENTER
    """
    # Explicit SimulatedTerminalWorld -- deterministic canned
    # responses, independent of whether a real pty is spawnable in
    # this environment, and independent of real shell output (which
    # won't match the literal strings asserted below).
    motor = MotorCortex(world=SimulatedTerminalWorld())
    goal = "List files"

    assert motor.world.screen == "$ "

    r1 = motor.cycle(goal)
    assert r1["key"] == "l"
    assert r1["screen"].endswith("$ l")

    r2 = motor.cycle(goal)
    assert r2["key"] == "s"
    assert r2["screen"].endswith("$ ls")

    r3 = motor.cycle(goal)
    assert r3["key"] == "ENTER"
    assert "file1.txt" in r3["screen"]

    print("✓ single cycle matches worked example")
    return True


def test_terminal_rejects_multi_key():
    """
    TerminalWorld.press() must reject anything that isn't a single
    character or ENTER/BACKSPACE -- this is the runtime enforcement of
    "StudentQwen only ever produces one keystroke," not just a
    docstring promise.
    """
    world = SimulatedTerminalWorld()
    try:
        world.press("ls")
    except ValueError:
        print("✓ TerminalWorld rejects multi-character keys")
        return True

    raise AssertionError("TerminalWorld.press('ls') should have raised")


def test_student_qwen_has_no_infrastructure_imports():
    """
    Structural check for the information-hiding rule: StudentQwen's
    module must not import terminal_world or motor_cortex. Inspects
    actual imports (not just docstring text) so this can't pass by
    accident if someone adds a real import later without updating the
    comment above it.
    """
    import ast
    import inspect
    import llms.student_qwen as student_qwen_module

    source = inspect.getsource(student_qwen_module)
    tree = ast.parse(source)

    imported_names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported_names.add(node.module)

    forbidden = {"terminal_world", "motor_cortex"}
    violations = imported_names & forbidden

    assert not violations, (
        f"llms/student_qwen.py imports {violations} -- this violates "
        f"the information-hiding rule (StudentQwen should only know "
        f"about the screen and its goal)."
    )

    print("✓ StudentQwen has no terminal_world/motor_cortex imports")
    return True


def test_think_returns_only_thought_and_key():
    """
    StudentQwen.think() should return exactly {"thought", "key"} --
    not a command string, not code, not anything that would let a
    caller skip the keystroke-by-keystroke loop.
    """
    student = StudentQwen()
    action = student.think(screen="$ ", goal="List files")

    assert set(action.keys()) == {"thought", "key"}
    assert isinstance(action["key"], str)
    assert action["key"] in ("ENTER", "BACKSPACE") or len(action["key"]) == 1

    print("✓ think() returns only thought/key, single keystroke")
    return True


def test_pty_terminal_real_shell():
    """
    Spawns a real shell via PtyTerminalWorld and runs one real
    command, confirming actual process output reaches `screen` --
    not the simulation's canned strings. Skips (rather than failing)
    on environments where a pty can't be spawned, since
    default_terminal_world() already handles that gracefully for real
    use; this test only needs to confirm the real path works when it
    *can* run.
    """
    from terminal_world import PtyTerminalWorld

    try:
        world = PtyTerminalWorld()
    except (OSError, AttributeError) as e:
        print(f"⊘ skipped real-pty test (no usable pty here: {e})")
        return True

    try:
        for ch in "echo hi":
            world.press(ch)
        world.press("ENTER")

        assert "hi" in world.screen, world.screen
        print("✓ PtyTerminalWorld runs a real command")
        return True
    finally:
        world.close()


def main():
    tests = [
        test_single_cycle_matches_worked_example,
        test_terminal_rejects_multi_key,
        test_student_qwen_has_no_infrastructure_imports,
        test_think_returns_only_thought_and_key,
        test_pty_terminal_real_shell,
    ]

    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"✗ {test.__name__} FAILED: {e}")

    print()
    print(f"{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
