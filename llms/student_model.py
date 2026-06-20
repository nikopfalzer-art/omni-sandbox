"""
Real model client for student_lm.StudentLM. This is the seam that was
marked in student_lm.py's _attempt_code -- a real implementation of
"the student thinks about the task and writes code."

Talks to a local Ollama server (matches this project's stated
intent -- "local LLM attached", Qwen as the target student model) via
its native /api/chat endpoint. No API key: Ollama is unauthenticated
by default on localhost. The provider-specific bit is isolated to
_call_model() -- swapping to a different local server or a hosted API
means rewriting that one method and nothing else in this file or in
student_lm.py.

Design choices, per the discussion this came from:

- The model receives the RAW TASK TEXT ("Create open_file.py that
  prints opened"), not a pre-parsed (filename, expected_output) pair.
  Pre-parsing the answer's shape for the model was itself a smaller
  version of the same cheating CodeSkill did -- the model should have
  to read the task and figure out the filename and what to print,
  the same way a person would. Grading still uses the parsed
  expected_output behind the scenes (see student_lm.py / sandbox.py),
  but that parsing is now invisible to the model itself.
- generate() takes (task_text, mastery, mentor_message=None,
  memories=None). `memories` is accepted now and threaded into the
  prompt even though nothing upstream populates it richly yet --
  see _build_prompt for where "Recent Failures: ..." would go once
  run.py passes more than the current task's own memory events.
- The prompt explicitly tells the model it's a student and mistakes
  are acceptable. Without this, a strong general-purpose coding model
  will optimize for "the objectively correct answer" rather than
  "a plausible attempt for where this skill's mastery currently is" --
  which defeats the purpose of mastery-gated difficulty entirely if
  the model always just gets it right regardless of mastery.
"""

import os
import re
import urllib.request
import json


# Override with OLLAMA_MODEL / OLLAMA_HOST env vars, or pass model=/
# host= explicitly when constructing StudentModel. "qwen2.5-coder" is
# the natural default given the project's stated target student model
# (Qwen) -- swap to whatever tag you've actually pulled, e.g. plain
# "qwen2.5" or "qwen2.5-coder:7b".
DEFAULT_MODEL = "qwen2.5-coder"
DEFAULT_HOST = "http://localhost:11434"
MAX_TOKENS = 512


class StudentModel:
    """
    Real LLM-backed student. generate() returns a string of Python
    source code -- nothing else parses or validates it; that's
    student_lm.StudentLM's job (it writes the file) and sandbox.py's
    job (it grades the result).

    Talks to Ollama (default http://localhost:11434), not a hosted
    API -- no API key involved. If the server can't be reached (not
    running, wrong host, model not pulled), generate() raises
    StudentModelError rather than silently returning something fake --
    student_lm.py decides what to do when that happens (currently:
    fall back to the old stub coin-flip behavior, see student_lm.py's
    docstring).
    """

    def __init__(self, model=None, host=None):
        self.model = model or os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
        self.host = (
            host or os.environ.get("OLLAMA_HOST", DEFAULT_HOST)
        ).rstrip("/")

    def generate(
        self,
        task_text,
        mastery,
        mentor_message=None,
        memories=None,
    ):
        prompt = self._build_prompt(
            task_text, mastery, mentor_message, memories
        )

        response_text = self._call_model(prompt)
        return self._extract_code(response_text)

    def _build_prompt(self, task_text, mastery, mentor_message, memories):
        """
        Everything the model sees. Kept as one method so the full
        prompt shape is visible in one place rather than assembled
        piecemeal across the file.
        """
        sections = [
            "You are a student learning to write simple Python "
            "scripts.",
            "",
            "You are a student. Mistakes are acceptable.",
            "Attempt the task using your current understanding.",
            "Do not strive for a perfect, polished answer -- write "
            "what you believe is correct right now, the way a real "
            "student attempting this skill for roughly the "
            f"{self._mastery_phrase(mastery)} time would.",
            "",
            f"Task: {task_text}",
        ]

        if memories:
            recent = self._format_memories(memories)
            if recent:
                sections += ["", "Recent history:", recent]

        if mentor_message:
            sections += ["", mentor_message]

        sections += [
            "",
            "Respond with ONLY the Python code for this task -- no "
            "explanation, no markdown fences, just the code that "
            "should go in the file.",
        ]

        return "\n".join(sections)

    def _mastery_phrase(self, mastery):
        if mastery < 0.2:
            return "first"
        if mastery < 0.5:
            return "few"
        if mastery < 0.8:
            return "several"
        return "many"

    def _format_memories(self, memories, limit=5):
        """
        memories is expected to be the same list of plain strings
        Memory.recent() already produces elsewhere in this codebase
        (e.g. "Succeeded: ...", "Failed: ..."). Only the most recent
        few are included and only failures are surfaced by name --
        the model doesn't need a full transcript, just a sense of
        what's gone wrong recently, mirroring the "Recent Failures:"
        sketch from the design discussion.
        """
        failures = [m for m in memories if m.startswith("Failed:")]
        if not failures:
            return ""

        lines = [f"- {m}" for m in failures[-limit:]]
        return "\n".join(lines)

    def _call_model(self, prompt):
        """
        THE PROVIDER-SPECIFIC SEAM: everything above this method is
        prompt construction that doesn't care which server answers it;
        everything below assumes a plain string response. Swapping to
        a hosted API instead of Ollama means replacing this method's
        body (and the DEFAULT_MODEL/DEFAULT_HOST constants and
        __init__ above) -- _build_prompt, _extract_code, and
        generate()'s signature shouldn't need to change.

        Uses Ollama's native /api/chat with stream: false so the whole
        response comes back as one JSON object rather than needing to
        read newline-delimited streaming chunks.
        """
        body = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "num_predict": MAX_TOKENS,
            },
        }).encode("utf-8")

        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as e:
            raise StudentModelError(
                f"Could not reach Ollama at {self.host} "
                f"(model={self.model!r}): {e}. Is `ollama serve` "
                f"running and has `ollama pull {self.model}` been "
                f"run?"
            ) from e

        try:
            return payload["message"]["content"]
        except (KeyError, TypeError) as e:
            raise StudentModelError(
                f"Unexpected response shape from Ollama: {payload}"
            ) from e

    def _extract_code(self, response_text):
        """
        The model was asked for code only, but strip markdown fences
        defensively in case it adds them anyway -- this is exactly the
        kind of "real models fail differently than the stub" case
        worth handling explicitly rather than letting a stray ```
        line get written into the workspace file and graded as a
        syntax error that wasn't really the student's mistake.
        """
        text = response_text.strip()

        fence_match = re.search(
            r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL
        )
        if fence_match:
            return fence_match.group(1).strip() + "\n"

        return text + ("\n" if not text.endswith("\n") else "")


class StudentModelError(Exception):
    """
    Raised when the model can't be reached or returns something
    unusable. Deliberately a distinct exception type (not a bare
    Exception/ValueError) so student_lm.py can catch this specifically
    and fall back to stub behavior, rather than accidentally swallowing
    unrelated bugs.
    """
    pass
