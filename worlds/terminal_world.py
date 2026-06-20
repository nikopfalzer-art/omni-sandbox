"""Terminal world - simulates a shell environment that responds to motor actions."""

import subprocess
import os
from typing import List, Dict, Any


class TerminalWorld:
    """Simulates a terminal environment that receives keypresses and executes commands."""

    def __init__(self, sandbox_dir: str = None):
        """
        Initialize the terminal world.

        Args:
            sandbox_dir: Directory to execute commands in. Defaults to current directory.
        """
        self.current_line = ""
        self.screen_buffer = []
        self.sandbox_dir = sandbox_dir or os.getcwd()
        self.command_history = []

    def keypress(self, key: str) -> Dict[str, Any]:
        """
        Process a keypress in the terminal world.

        Args:
            key: The key pressed (e.g., "a", "l", "ENTER", etc.)

        Returns:
            dict: Contains the current state and any output from command execution
        """
        result = {
            "key": key,
            "line": self.current_line,
            "executed": False,
            "output": None,
        }

        if key == "ENTER":
            # Execute the command
            if self.current_line.strip():
                output = self._execute_command(self.current_line)
                result["executed"] = True
                result["output"] = output
                self.screen_buffer.append(f"$ {self.current_line}")
                self.screen_buffer.extend(output)
                self.command_history.append(self.current_line)
                self.current_line = ""
            result["line"] = self.current_line

        elif key == "BACKSPACE":
            # Remove last character
            self.current_line = self.current_line[:-1]

        elif key == "SPACE":
            # Add space
            self.current_line += " "

        else:
            # Add character to current line
            self.current_line += key

        result["line"] = self.current_line
        return result

    def _execute_command(self, command: str) -> List[str]:
        """
        Execute a command in the sandbox directory.

        Args:
            command: The shell command to execute

        Returns:
            List of output lines from the command
        """
        try:
            # Run the command and capture output
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.sandbox_dir,
                capture_output=True,
                text=True,
                timeout=5,
            )

            # Collect output lines
            output = []
            if result.stdout:
                output.extend(result.stdout.strip().split("\n"))
            if result.stderr:
                output.extend(result.stderr.strip().split("\n"))
            if not output:
                output = [""]

            return output

        except subprocess.TimeoutExpired:
            return ["[Command timed out]"]
        except Exception as e:
            return [f"[Error: {str(e)}]"]

    def get_screen_buffer(self) -> List[str]:
        """Get the current screen buffer."""
        return self.screen_buffer.copy()

    def get_current_line(self) -> str:
        """Get the current command line being typed."""
        return self.current_line

    def clear_screen(self):
        """Clear the screen buffer."""
        self.screen_buffer = []

    def get_history(self) -> List[str]:
        """Get the command history."""
        return self.command_history.copy()

    def get_screen(self) -> str:
        """
        Get the complete screen buffer as a formatted string.
        This is the organism's "vision" of the terminal.

        Returns:
            str: Formatted screen display (history + current prompt line)
        """
        screen_lines = []

        # Add previous commands and output
        for line in self.screen_buffer:
            screen_lines.append(line)

        # Add the current prompt line with current typing
        if self.current_line:
            screen_lines.append(f"$ {self.current_line}")
        else:
            screen_lines.append("$ ")

        # Join with newlines
        return "\n".join(screen_lines)
