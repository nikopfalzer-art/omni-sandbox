from .actions import KeyPress, KEYS


class MotorCortex:
    """Motor cortex that processes and records motor actions (keypresses)."""

    def __init__(self):
        self.history = []

    def press(self, key):
        """
        Record a keypress action.

        Args:
            key: The key to press (must be in KEYS vocabulary)

        Returns:
            dict: Action record with "action" and "key" fields
        """
        # Validate the key
        if key not in KEYS:
            raise ValueError(f"Invalid key: {key}. Must be one of {KEYS}")

        # Record the action
        action = {
            "action": "keypress",
            "key": key
        }
        self.history.append(key)

        return action

    def get_history(self):
        """Return the history of keypresses."""
        return self.history.copy()

    def clear_history(self):
        """Clear the history."""
        self.history = []
