from dataclasses import dataclass

# Complete action vocabulary
KEYS = [
    # Letters
    "a", "b", "c", "d", "e", "f", "g", "h", "i", "j",
    "k", "l", "m", "n", "o", "p", "q", "r", "s", "t",
    "u", "v", "w", "x", "y", "z",
    # Numbers
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    # Special keys
    "SPACE", "ENTER", "BACKSPACE", "TAB", "DELETE",
    "UP", "DOWN", "LEFT", "RIGHT",
]


@dataclass
class KeyPress:
    key: str

    def validate(self):
        """Validate that the key is in our vocabulary."""
        if self.key not in KEYS:
            raise ValueError(f"Invalid key: {self.key}. Must be one of {KEYS}")
        return True