"""Integrated student loop - Phase 3 and Phase 4 demonstration."""

from organs.motor import MotorCortex
from worlds import TerminalWorld
from llms.student_lm import StudentLM
import tempfile
import os


def test_phase3_screen_buffer():
    """Test Phase 3: Screen Buffer formatting."""
    print("=" * 60)
    print("PHASE 3: Screen Buffer (Organism Vision)")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test files
        for fname in ["hello.py", "notes.txt"]:
            with open(os.path.join(tmpdir, fname), "w") as f:
                f.write(f"# {fname}\n")

        world = TerminalWorld(sandbox_dir=tmpdir)

        # Simulate typing and executing "ls"
        world.keypress("l")
        world.keypress("s")
        world.keypress("ENTER")

        # Get the formatted screen
        screen = world.get_screen()
        print("Raw screen buffer:")
        print(repr(screen))
        print()
        print("Formatted screen:")
        print(screen)
        print()


def test_phase4_student_loop():
    """Test Phase 4: Student Loop with LM thinking."""
    print("=" * 60)
    print("PHASE 4: Student Loop - Screen → Student → Keypress → World")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test files
        for fname in ["hello.py", "notes.txt"]:
            with open(os.path.join(tmpdir, fname), "w") as f:
                f.write(f"# {fname}\n")

        # Initialize components
        world = TerminalWorld(sandbox_dir=tmpdir)
        student = StudentLM(verbose=True)
        motor = MotorCortex()

        goal = "List files"
        max_steps = 10
        step = 0

        print(f"Goal: {goal}\n")

        # Main loop
        while step < max_steps:
            # Get current screen (organism's vision)
            screen = world.get_screen()

            print(f"--- Step {step + 1} ---")
            print(f"Screen: {repr(screen)}")
            print()

            # Student thinks about the screen and decides on action
            action = student.think(screen, goal)
            print(f"Student decides: {action}")
            print()

            # Record action in motor cortex
            motor.press(action["key"])

            # World processes the keypress
            result = world.keypress(action["key"])
            print(f"World state: line='{result['line']}', executed={result['executed']}")
            if result["executed"]:
                print(f"Output: {result['output']}")
            print()

            step += 1

            # Stop if command was executed
            if result["executed"]:
                print("Command executed! Goal achieved.")
                break

        # Print final results
        print("\n" + "=" * 60)
        print("FINAL RESULTS")
        print("=" * 60)
        print(f"Final screen:\n{world.get_screen()}")
        print(f"\nMotor history: {motor.get_history()}")
        print(f"Thoughts recorded: {len(student.get_thought_history())}")


if __name__ == "__main__":
    test_phase3_screen_buffer()
    print("\n")
    test_phase4_student_loop()
