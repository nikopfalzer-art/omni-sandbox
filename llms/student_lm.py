"""Student Language Model - thinks about the screen and generates keypresses."""

import json
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class StudentThought:
    """Represents a student's thought and decision."""
    screen: str
    goal: str
    reasoning: str
    action: str
    key: str


class StudentLM:
    """
    Student Language Model that observes the screen and generates motor actions.
    
    Loop:
        Screen → Student.think() → Keypress → World → Screen → Student.think()...
    """

    def __init__(self, model_name: str = "gpt-4", verbose: bool = False):
        """
        Initialize the StudentLM.

        Args:
            model_name: Name of the LLM to use (e.g., "gpt-4", "claude-3")
            verbose: Whether to print reasoning
        """
        self.model_name = model_name
        self.verbose = verbose
        self.thought_history = []

    def think(self, screen: str, goal: str = "") -> Dict[str, Any]:
        """
        Observe the screen and decide on a motor action.

        Args:
            screen: Current screen buffer (the organism's "vision")
            goal: High-level goal (e.g., "List files", "Create a file")

        Returns:
            dict: Action with "action" and "key" fields (compatible with MotorCortex)
        """
        # Build the prompt
        prompt = self._build_prompt(screen, goal)

        # Call the LLM (stub for now - will integrate with actual LLM)
        response = self._call_llm(prompt)

        # Parse the response
        action_dict = self._parse_response(response)

        # Record the thought
        thought = StudentThought(
            screen=screen,
            goal=goal,
            reasoning=response.get("reasoning", ""),
            action=response.get("action", ""),
            key=response.get("key", ""),
        )
        self.thought_history.append(thought)

        if self.verbose:
            print(f"[Screen] {screen[:50]}...")
            print(f"[Goal] {goal}")
            print(f"[Reasoning] {response.get('reasoning', '')}")
            print(f"[Action] {action_dict}")
            print()

        return action_dict

    def _build_prompt(self, screen: str, goal: str) -> str:
        """Build the prompt for the LLM."""
        return f"""You are a student learning to use the terminal.

Current screen:
{screen}

Goal: {goal}

What is the next key to press? Respond with a JSON object.
"""

    def _call_llm(self, prompt: str) -> Dict[str, Any]:
        """
        Call the language model.
        
        TODO: Integrate with actual LLM (OpenAI, Anthropic, etc.)
        For now, this is a stub that uses simple heuristics.
        """
        # Stub implementation - parse the screen to make simple decisions
        # In production, this would call an actual LLM API

        # For "List files" goal, we need to type "ls" then press ENTER
        if "List files" in prompt:
            # We'll track via the screen content what stage we're at
            if "$ l" in prompt and "$ ls" not in prompt:
                # We've typed "l", now type "s"
                return {
                    "reasoning": "Typing 's' to complete 'ls' command",
                    "action": "keypress",
                    "key": "s",
                }
            elif "$ ls" in prompt:
                # We've typed "ls", now press ENTER to execute
                return {
                    "reasoning": "Command 'ls' ready, pressing ENTER to execute",
                    "action": "keypress",
                    "key": "ENTER",
                }
            else:
                # Fresh prompt or blank line - start typing "l"
                return {
                    "reasoning": "Starting to type 'ls' command for List files goal",
                    "action": "keypress",
                    "key": "l",
                }
        
        # Default: press ENTER to execute
        return {
            "reasoning": "Pressing ENTER to execute current command",
            "action": "keypress",
            "key": "ENTER",
        }

    def _parse_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse and validate the LLM response."""
        return {
            "action": response.get("action", "keypress"),
            "key": response.get("key", "ENTER"),
        }

    def get_thought_history(self):
        """Return the history of student thoughts."""
        return self.thought_history.copy()

    def clear_history(self):
        """Clear the thought history."""
        self.thought_history = []
