"""
Real model client for llms.student_qwen.StudentQwen. Same pattern as
llms/student_model.py (Ollama, no API key, /api/chat,
StudentModelError-style fallback on failure) but for the keypress
loop: generate() returns {"thought": str, "key": str} instead of a
code string.

One Ollama call per keystroke, matching the design note literally --
the model sees the current screen, picks exactly one key, and the
caller (StudentQwen.think -> MotorCortex.cycle) re-observes the screen
after that key lands before asking again. This is slower than having
the model decide a whole command in one call, but it's the actual
shape described: a student who can't see the result of a command until
after pressing Enter has to operate one keystroke at a time, the same
way a person learning a CLI does.

The harder part of this client isn't the API call -- it's turning
"whatever a language model says back" into exactly one valid keystroke
for terminal_world.TerminalWorld.press(), which raises ValueError on
anything else. See _extract_key.
"""

import os
import re
import json
import urllib.request


DEFAULT_MODEL = "qwen2.5-coder"
DEFAULT_HOST = "http://localhost:11434"
MAX_TOKENS = 100  # one key + brief reasoning; this should always be short

_SPECIAL_KEYS = {"ENTER", "BACKSPACE"}


class QwenModel:
    """
    Real LLM-backed keypress student. generate() returns
    {"thought": str, "key": str} -- "key" is guaranteed to be either
    one of _SPECIAL_KEYS or a single character, never a longer string,
    so it's always safe to hand directly to TerminalWorld.press().

    Talks to Ollama, same as llms/student_model.py's StudentModel --
    see that file for the no-API-key / OLLAMA_HOST+OLLAMA_MODEL
    rationale, identical here.
    """

    def __init__(self, model=None, host=None):
        self.model = model or os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
        self.host = (
            host or os.environ.get("OLLAMA_HOST", DEFAULT_HOST)
        ).rstrip("/")

    def generate(self, screen, goal, skills=None, mentor_message=None):
        prompt = self._build_prompt(screen, goal, skills, mentor_message)
        response_text = self._call_model(prompt)
        return self._parse_response(response_text)

    def _build_prompt(self, screen, goal, skills, mentor_message):
        sections = [
            "You are operating a terminal, one keystroke at a time.",
            "You cannot see the result of a command until you press "
            "ENTER -- decide only the single next key to press.",
            "",
            f"Goal: {goal}",
            "",
            "Screen:",
            screen,
        ]

        if skills:
            sections += ["", f"Your current skill levels: {skills}"]

        if mentor_message:
            sections += ["", mentor_message]

        sections += [
            "",
            "What single key do you press next? It must be exactly "
            "one of: a single printable character, ENTER, or "
            "BACKSPACE -- never a whole word or command.",
            "",
            "Respond in exactly this format, two lines:",
            "THOUGHT: <one short sentence>",
            "KEY: <the single key>",
        ]

        return "\n".join(sections)

    def _call_model(self, prompt):
        """
        THE PROVIDER-SPECIFIC SEAM -- identical shape to
        StudentModel._call_model in student_model.py. Swapping
        providers means rewriting this method only.
        """
        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"num_predict": MAX_TOKENS},
        }).encode("utf-8")

        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as e:
            raise QwenModelError(
                f"Could not reach Ollama at {self.host} "
                f"(model={self.model!r}): {e}. Is `ollama serve` "
                f"running and has `ollama pull {self.model}` been "
                f"run?"
            ) from e

        try:
            return payload["message"]["content"]
        except (KeyError, TypeError) as e:
            raise QwenModelError(
                f"Unexpected response shape from Ollama: {payload}"
            ) from e

    def _parse_response(self, text):
        """
        Turns the model's free-text response into {"thought", "key"}
        with "key" guaranteed valid for TerminalWorld.press(). This is
        the part that actually needed care: a model asked for "the
        single next key" will sometimes answer "l" and sometimes
        answer "press the letter l" or "ls" or "'l'" -- anything that
        isn't strict parsing has to be normalized down to one
        character or a special key, not handed to press() as-is and
        let it raise.
        """
        thought = ""
        key_line = text

        thought_match = re.search(
            r"THOUGHT:\s*(.+)", text, re.IGNORECASE
        )
        if thought_match:
            thought = thought_match.group(1).strip().splitlines()[0]

        key_match = re.search(r"KEY:\s*(.+)", text, re.IGNORECASE)
        if key_match:
            key_line = key_match.group(1).strip()

        key = self._extract_key(key_line)

        if not thought:
            thought = text.strip().splitlines()[0] if text.strip() else ""

        return {"thought": thought, "key": key}

    def _extract_key(self, raw):
        """
        Normalizes whatever the model said for the key into exactly
        one valid TerminalWorld.press() argument. Falls back to a
        space character if nothing usable is found -- a harmless,
        recoverable "no-op-ish" key rather than raising out of
        StudentQwen.think() and crashing whatever's driving the loop.
        """
        raw = raw.strip().strip("'\"`.")

        upper = raw.upper()
        for special in _SPECIAL_KEYS:
            if special in upper:
                return special

        # Strip leading filler phrases repeatedly -- a model might
        # stack several ("press the letter l"), and stripping only
        # once left "the letter l" unstripped and picked the wrong
        # character. Loop until nothing more matches.
        cleaned = raw
        prefix_pattern = re.compile(
            r"^(press|the letter|the key|key|type)\s*",
            re.IGNORECASE,
        )
        while True:
            new_cleaned = prefix_pattern.sub("", cleaned).strip().strip("'\"`")
            if new_cleaned == cleaned:
                break
            cleaned = new_cleaned

        if cleaned and len(cleaned) <= 3:
            # Short enough to confidently be "the key" rather than a
            # stray sentence fragment -- take its first character.
            return cleaned[0]

        # No clean KEY: line was found upstream (_parse_response
        # passed the whole free-text response here) -- search for a
        # quoted single character or a character right after "press"
        # anywhere in the text, rather than blindly taking the
        # response's first character (which, for something like
        # "I think you should press l", would wrongly return "I").
        quoted = re.search(r"['\"`]([^\s'\"`])['\"`]", raw)
        if quoted:
            return quoted.group(1)

        after_press = re.search(r"press\s+(?:the\s+)?(\w)", raw, re.IGNORECASE)
        if after_press:
            return after_press.group(1)

        return " "


class QwenModelError(Exception):
    """Raised when Ollama can't be reached or returns something unusable."""
    pass
