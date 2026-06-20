"""
TESTING STRATEGY: Motor Cortex & Student Loop
==============================================

This file outlines the testing approach and runs all test suites.
"""

import sys
import tempfile
import os
from pathlib import Path

# Add workspace to path
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox')

from organs.motor import MotorCortex, KEYS
from worlds import TerminalWorld
from llms.student_lm import StudentLM


class TestResults:
    """Track test results."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []
    
    def add(self, name, passed, message=""):
        self.tests.append((name, passed, message))
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    def report(self):
        print("\n" + "=" * 70)
        print("TEST RESULTS")
        print("=" * 70)
        for name, passed, message in self.tests:
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} | {name}")
            if message:
                print(f"     {message}")
        print("-" * 70)
        print(f"Total: {self.passed} passed, {self.failed} failed")
        print("=" * 70)
        return self.failed == 0


results = TestResults()


# =============================================================================
# UNIT TESTS: Motor Cortex
# =============================================================================

def test_motor_cortex_basic():
    """Test MotorCortex.press() records keypresses."""
    motor = MotorCortex()
    motor.press("a")
    motor.press("b")
    motor.press("c")
    
    history = motor.get_history()
    passed = history == ["a", "b", "c"]
    results.add("MotorCortex: basic press sequence", passed)


def test_motor_cortex_special_keys():
    """Test MotorCortex with special keys."""
    motor = MotorCortex()
    motor.press("l")
    motor.press("s")
    motor.press("ENTER")
    
    history = motor.get_history()
    passed = history == ["l", "s", "ENTER"]
    results.add("MotorCortex: special keys (ENTER)", passed)


def test_motor_cortex_invalid_key():
    """Test MotorCortex rejects invalid keys."""
    motor = MotorCortex()
    try:
        motor.press("INVALID")
        passed = False
        message = "Should have raised ValueError"
    except ValueError:
        passed = True
        message = ""
    results.add("MotorCortex: rejects invalid keys", passed, message)


def test_motor_cortex_history_copy():
    """Test that get_history() returns a copy."""
    motor = MotorCortex()
    motor.press("a")
    
    history1 = motor.get_history()
    history1.append("FAKE")
    history2 = motor.get_history()
    
    passed = history2 == ["a"]
    results.add("MotorCortex: history is copied", passed)


def test_motor_cortex_clear():
    """Test MotorCortex.clear_history()."""
    motor = MotorCortex()
    motor.press("a")
    motor.clear_history()
    
    passed = motor.get_history() == []
    results.add("MotorCortex: clear_history works", passed)


# =============================================================================
# UNIT TESTS: Terminal World
# =============================================================================

def test_world_basic_keypress():
    """Test TerminalWorld.keypress() builds command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("l")
        world.keypress("s")
        
        current = world.get_current_line()
        passed = current == "ls"
        results.add("TerminalWorld: keypress builds command", passed)


def test_world_space_key():
    """Test SPACE key adds space to command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("l")
        world.keypress("s")
        world.keypress("SPACE")
        world.keypress("a")
        
        current = world.get_current_line()
        passed = current == "ls a"
        results.add("TerminalWorld: SPACE key", passed)


def test_world_backspace_key():
    """Test BACKSPACE key deletes characters."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("h")
        world.keypress("e")
        world.keypress("l")
        world.keypress("l")
        world.keypress("o")
        world.keypress("BACKSPACE")
        world.keypress("BACKSPACE")
        
        current = world.get_current_line()
        passed = current == "hel"
        results.add("TerminalWorld: BACKSPACE key", passed)


def test_world_command_execution():
    """Test TerminalWorld executes commands."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test file
        with open(os.path.join(tmpdir, "test.txt"), "w") as f:
            f.write("content\n")
        
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        # Type "ls" and press ENTER
        for ch in "ls":
            world.keypress(ch)
        result = world.keypress("ENTER")
        
        passed = (
            result["executed"] and 
            "test.txt" in str(result["output"])
        )
        results.add("TerminalWorld: command execution", passed)


def test_world_screen_format():
    """Test TerminalWorld.get_screen() formatting."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("e")
        world.keypress("c")
        world.keypress("h")
        world.keypress("o")
        world.keypress("SPACE")
        world.keypress("h")
        world.keypress("i")
        
        screen = world.get_screen()
        
        # Should contain prompt and command being typed (may or may not have newlines yet)
        passed = (
            "echo hi" in screen and 
            "$" in screen
        )
        results.add("TerminalWorld: get_screen() formatting", passed)


def test_world_screen_after_execution():
    """Test screen shows command history after execution."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("e")
        world.keypress("c")
        world.keypress("h")
        world.keypress("o")
        world.keypress("SPACE")
        world.keypress("t")
        world.keypress("e")
        world.keypress("s")
        world.keypress("t")
        world.keypress("ENTER")
        
        screen = world.get_screen()
        
        # Should contain the executed command and its output
        passed = "echo test" in screen and "test" in screen
        results.add("TerminalWorld: screen shows history", passed)


# =============================================================================
# UNIT TESTS: Student LM
# =============================================================================

def test_student_think_basic():
    """Test StudentLM.think() returns valid action."""
    student = StudentLM()
    
    action = student.think("$ ", "List files")
    
    passed = (
        "action" in action and
        "key" in action and
        action["action"] == "keypress"
    )
    results.add("StudentLM: think() returns valid action", passed)


def test_student_thought_history():
    """Test StudentLM records thoughts."""
    student = StudentLM()
    
    student.think("$ ", "List files")
    student.think("$ l", "List files")
    student.think("$ ls", "List files")
    
    history = student.get_thought_history()
    passed = len(history) == 3
    results.add("StudentLM: records thought history", passed)


def test_student_clear_history():
    """Test StudentLM.clear_history()."""
    student = StudentLM()
    
    student.think("$ ", "List files")
    student.clear_history()
    
    passed = len(student.get_thought_history()) == 0
    results.add("StudentLM: clear_history works", passed)


# =============================================================================
# INTEGRATION TESTS: Full Loop
# =============================================================================

def test_integration_list_files():
    """Test complete loop: list files goal."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Setup
        for fname in ["file1.py", "file2.txt"]:
            with open(os.path.join(tmpdir, fname), "w") as f:
                f.write("test\n")
        
        motor = MotorCortex()
        world = TerminalWorld(sandbox_dir=tmpdir)
        student = StudentLM()
        
        # Run loop
        goal_achieved = False
        for step in range(20):
            screen = world.get_screen()
            action = student.think(screen, "List files")
            motor.press(action["key"])
            result = world.keypress(action["key"])
            
            if result["executed"] and any(
                fname in str(result["output"]) 
                for fname in ["file1.py", "file2.txt"]
            ):
                goal_achieved = True
                break
        
        passed = (
            goal_achieved and
            motor.get_history() == ["l", "s", "ENTER"]
        )
        results.add("Integration: list files goal", passed)


def test_integration_echo_command():
    """Test loop with echo command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        motor = MotorCortex()
        world = TerminalWorld(sandbox_dir=tmpdir)
        student = StudentLM()
        
        # Manually type: echo hello (converting space to SPACE key)
        command = "echo hello"
        for ch in command:
            key = "SPACE" if ch == " " else ch
            result = world.keypress(key)
            motor.press(key)
        
        result = world.keypress("ENTER")
        motor.press("ENTER")
        
        passed = (
            result["executed"] and
            "hello" in str(result["output"])
        )
        results.add("Integration: echo command", passed)


# =============================================================================
# EDGE CASE TESTS
# =============================================================================

def test_edge_empty_command():
    """Test pressing ENTER on empty line."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        result = world.keypress("ENTER")
        
        passed = result["executed"] == False  # Empty command not executed
        results.add("Edge case: empty command", passed)


def test_edge_invalid_command():
    """Test execution of invalid command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        for ch in "invalid_command_xyz":
            world.keypress(ch)
        
        result = world.keypress("ENTER")
        
        passed = result["executed"]  # Command attempted
        results.add("Edge case: invalid command execution", passed)


def test_edge_multiple_spaces():
    """Test multiple space characters."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("l")
        world.keypress("s")
        world.keypress("SPACE")
        world.keypress("SPACE")
        world.keypress("a")
        
        current = world.get_current_line()
        passed = current == "ls  a"
        results.add("Edge case: multiple spaces", passed)


def test_edge_backspace_at_start():
    """Test BACKSPACE on empty line."""
    with tempfile.TemporaryDirectory() as tmpdir:
        world = TerminalWorld(sandbox_dir=tmpdir)
        
        world.keypress("BACKSPACE")  # Should not error
        
        current = world.get_current_line()
        passed = current == ""
        results.add("Edge case: backspace at start", passed)


# =============================================================================
# MAIN TEST RUNNER
# =============================================================================

def run_all_tests():
    """Run all test suites."""
    print("\n" + "=" * 70)
    print("RUNNING TEST SUITE: Motor Cortex & Student Loop")
    print("=" * 70)
    
    # Unit Tests
    print("\n[UNIT TESTS: Motor Cortex]")
    test_motor_cortex_basic()
    test_motor_cortex_special_keys()
    test_motor_cortex_invalid_key()
    test_motor_cortex_history_copy()
    test_motor_cortex_clear()
    
    print("\n[UNIT TESTS: Terminal World]")
    test_world_basic_keypress()
    test_world_space_key()
    test_world_backspace_key()
    test_world_command_execution()
    test_world_screen_format()
    test_world_screen_after_execution()
    
    print("\n[UNIT TESTS: Student LM]")
    test_student_think_basic()
    test_student_thought_history()
    test_student_clear_history()
    
    print("\n[INTEGRATION TESTS]")
    test_integration_list_files()
    test_integration_echo_command()
    
    print("\n[EDGE CASE TESTS]")
    test_edge_empty_command()
    test_edge_invalid_command()
    test_edge_multiple_spaces()
    test_edge_backspace_at_start()
    
    # Report results
    success = results.report()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
