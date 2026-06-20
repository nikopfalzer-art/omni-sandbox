"""Test the motor cortex and terminal world."""

from organs.motor import MotorCortex
from worlds import TerminalWorld
import tempfile
import os


def test_motor_cortex():
    """Test Phase 1: Motor Cortex."""
    print("=" * 50)
    print("PHASE 1: Motor Cortex Test")
    print("=" * 50)

    motor = MotorCortex()

    # Execute test sequence: "ls\n"
    motor.press("l")
    motor.press("s")
    motor.press("ENTER")

    history = motor.get_history()
    print(f"History: {history}")
    print(f"Expected: ['l', 's', 'ENTER']")
    print(f"Match: {history == ['l', 's', 'ENTER']}")
    print()


def test_terminal_world():
    """Test Phase 2: Terminal World."""
    print("=" * 50)
    print("PHASE 2: Terminal World Test")
    print("=" * 50)

    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test files
        test_files = ["hello.py", "notes.txt"]
        for fname in test_files:
            with open(os.path.join(tmpdir, fname), "w") as f:
                f.write(f"# Test file: {fname}\n")

        # Create terminal world
        world = TerminalWorld(sandbox_dir=tmpdir)

        print(f"Working directory: {tmpdir}")
        print()

        # Simulate typing "ls" and pressing ENTER
        print("Simulating: l -> s -> ENTER")
        world.keypress("l")
        world.keypress("s")
        result = world.keypress("ENTER")

        print(f"Result: {result}")
        print(f"Executed: {result['executed']}")
        print(f"Output: {result['output']}")
        print()

        # Check screen buffer
        screen = world.get_screen_buffer()
        print("Screen buffer:")
        for line in screen:
            print(f"  {line}")
        print()

        # Verify output contains our test files
        output_str = "\n".join(result["output"])
        print(f"Contains 'hello.py': {'hello.py' in output_str}")
        print(f"Contains 'notes.txt': {'notes.txt' in output_str}")


if __name__ == "__main__":
    test_motor_cortex()
    print()
    test_terminal_world()
