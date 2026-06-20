"""
Phase 3 & 4: Screen Buffer and Student Loop Integration

This module demonstrates the complete learning loop:
    Screen (Organism Vision) → Student (LM Thinking) → Keypress → World → Screen → ...

Phase 3: Screen Buffer (Organism Vision)
- TerminalWorld.get_screen() returns a formatted string representation
- This is what the organism "sees"
- Example: "$ ls\nhello.py\nnotes.txt\n$ "

Phase 4: Student Loop (LM Thinking)
- StudentLM.think(screen, goal) observes the screen
- Returns a keypress action based on the goal
- Loop continues until goal is achieved
"""

from organs.motor import MotorCortex
from worlds import TerminalWorld
from llms.student_lm import StudentLM
import tempfile
import os


def test_phase3_and_4():
    """Complete integration test: Screen Buffer + Student Loop."""
    print("=" * 70)
    print("PHASE 3 & 4: Screen Buffer + Student Loop Integration")
    print("=" * 70)
    print()

    with tempfile.TemporaryDirectory() as tmpdir:
        # Setup sandbox
        for fname in ["hello.py", "notes.txt", "config.json"]:
            with open(os.path.join(tmpdir, fname), "w") as f:
                f.write(f"# {fname}\n")

        # Initialize components
        world = TerminalWorld(sandbox_dir=tmpdir)
        student = StudentLM(verbose=False)
        motor = MotorCortex()

        goal = "List files"
        print(f"Goal: {goal}")
        print(f"Working directory: {tmpdir}")
        print()

        # Main integration loop
        print("LOOP: Screen → Student → Keypress → World")
        print("-" * 70)

        step = 0
        max_steps = 20
        goal_achieved = False

        while step < max_steps and not goal_achieved:
            step += 1

            # 1. Get screen (organism's vision)
            screen = world.get_screen()

            # 2. Student thinks about the screen
            action = student.think(screen, goal)

            # 3. Motor records the action
            motor.press(action["key"])

            # 4. World processes the keypress
            result = world.keypress(action["key"])

            # Print loop state
            print(f"Step {step:2d} | Key: {action['key']:8s} | Line: '{result['line']:10s}' | Executed: {result['executed']}")

            # Check if goal is achieved
            if result["executed"] and "hello.py" in str(result["output"]):
                goal_achieved = True

        print("-" * 70)
        print()

        # Final results
        print("RESULTS:")
        print()
        print("Final Screen (Organism's Vision):")
        print(world.get_screen())
        print()

        print(f"Motor History: {motor.get_history()}")
        print(f"Steps taken: {step}")
        print(f"Goal achieved: {goal_achieved}")
        print(f"Thoughts recorded: {len(student.get_thought_history())}")
        print()

        # Print a thought for inspection
        if student.get_thought_history():
            thought = student.get_thought_history()[-1]
            print("Last Student Thought:")
            print(f"  Screen: {repr(thought.screen[:30])}...")
            print(f"  Reasoning: {thought.reasoning}")
            print(f"  Action: {thought.key}")


if __name__ == "__main__":
    test_phase3_and_4()
