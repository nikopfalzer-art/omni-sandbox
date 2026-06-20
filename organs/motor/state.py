"""Motor state tracking."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class MotorState:
    """Tracks the current state of motor actions."""

    current_command: str = ""
    commands_executed: List[str] = field(default_factory=list)
    last_action: str = ""

    def reset(self):
        """Reset the motor state."""
        self.current_command = ""
        self.last_action = ""

    def add_char(self, char: str):
        """Add a character to the current command."""
        self.current_command += char

    def execute_command(self):
        """Mark a command as executed."""
        if self.current_command:
            self.commands_executed.append(self.current_command)
            result = self.current_command
            self.current_command = ""
            return result
        return None
