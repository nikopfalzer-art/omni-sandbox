"""
Owns the terminal the keypress-level student operates against. This is
infrastructure, not intelligence -- it owns the screen buffer and
knows how to apply a single keystroke to it. It has no idea a student
exists (student_qwen.py never imports this module; see its
information-hiding docstring).

Two implementations, same contract (`screen` property, `press(key)`
method):

  PtyTerminalWorld     -- a real shell process via pty.fork(), spawned
                          inside WORKSPACE_DIR (the same directory
                          StudentLM's file-writing attempts are
                          confined to). This is the real thing.
  SimulatedTerminalWorld -- the original in-memory simulation (ls/pwd
                          canned responses only). Kept for environments
                          without a usable pty (no Unix pty support,
                          e.g. some CI/Windows contexts) and for fast,
                          deterministic tests -- test_motor_cortex.py
                          uses this one specifically so it doesn't
                          depend on a real shell being spawnable.

default_terminal_world() picks PtyTerminalWorld when possible and
falls back to SimulatedTerminalWorld otherwise -- same fallback shape
as student_lm.StudentLM falling back to its stub when no real model is
reachable. motor_cortex.MotorCortex uses this by default.
"""

import os
import pty
import select
import signal
import time

from config import WORKSPACE_DIR


class SimulatedTerminalWorld:
    """
    In-memory simulation of a single-line shell prompt. No real
    process -- a handful of canned responses (ls, pwd) just enough to
    demonstrate the screen -> key -> screen loop without needing a
    spawnable shell. See module docstring for when this is used
    instead of PtyTerminalWorld.
    """

    PROMPT = "$ "

    _RESPONSES = {
        "ls": "file1.txt  file2.txt  notes.md",
        "pwd": "/home/omni/workspace",
    }

    def __init__(self):
        self._lines = [self.PROMPT]

    @property
    def screen(self):
        return "\n".join(self._lines)

    def press(self, key):
        if key == "ENTER":
            self._run_current_line()
        elif key == "BACKSPACE":
            self._backspace()
        elif len(key) == 1:
            self._lines[-1] += key
        else:
            raise ValueError(
                f"press() expects a single character or "
                f"ENTER/BACKSPACE, got {key!r}."
            )
        return self.screen

    def _backspace(self):
        current = self._lines[-1]
        if current.endswith(self.PROMPT) or len(current) <= len(self.PROMPT):
            return
        self._lines[-1] = current[:-1]

    def _run_current_line(self):
        current = self._lines[-1]
        command = current[len(self.PROMPT):].strip()
        output = self._RESPONSES.get(
            command,
            f"{command}: command not found" if command else "",
        )
        if output:
            self._lines.append(output)
        self._lines.append(self.PROMPT)

    def close(self):
        pass


class PtyTerminalWorld:
    """
    A real shell, spawned via pty.fork() and rooted in WORKSPACE_DIR --
    the same directory StudentLM's attempts are confined to, so the
    keypress-level student can't reach outside that boundary either.

    `screen` is the full captured output buffer since spawn (a real
    terminal doesn't track "current line" for us -- the shell echoes
    keystrokes and prompts back over the pty, and that's what
    accumulates here). `press(key)` writes one key's worth of bytes to
    the pty and drains whatever output is available before returning,
    so the caller sees the effect of that single keystroke (echo,
    any command output once ENTER is pressed) without blocking
    indefinitely on a process that's just sitting at a prompt.
    """

    # How long to wait for output after a keystroke before giving up
    # and returning whatever's accumulated so far. Long enough for a
    # quick command (ls, pwd, echo) to finish; a student-driven loop
    # shouldn't be running anything slower than that.
    READ_TIMEOUT = 2.0

    def __init__(self, cwd=None, shell="/bin/sh"):
        self.cwd = str(cwd or WORKSPACE_DIR)
        self.shell = shell
        self._buffer = ""
        self._spawn()

    def _spawn(self):
        pid, fd = pty.fork()
        if pid == 0:
            # Child: become the shell, rooted in the workspace.
            os.chdir(self.cwd)
            os.execvp(self.shell, [self.shell])
            os._exit(1)  # pragma: no cover -- only reached if exec fails

        self.pid = pid
        self.fd = fd
        self._drain(initial=True)

    def _drain(self, initial=False):
        """
        Reads whatever output is currently available without blocking
        past READ_TIMEOUT, appending it to the buffer. Used both right
        after spawn (to capture the initial prompt) and after every
        press() (to capture echo + any command output).
        """
        deadline = time.time() + (self.READ_TIMEOUT if initial else 0.3)
        got_any = False

        while time.time() < deadline:
            ready, _, _ = select.select([self.fd], [], [], 0.1)
            if not ready:
                if got_any:
                    break
                continue
            try:
                chunk = os.read(self.fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            self._buffer += chunk.decode("utf-8", errors="replace")
            got_any = True
            # Once we've seen output, give it a brief extra window in
            # case more is still streaming, then stop -- avoids
            # waiting the full timeout on every single keystroke.
            deadline = min(deadline, time.time() + 0.3)

    @property
    def screen(self):
        return self._buffer

    def press(self, key):
        if key == "ENTER":
            os.write(self.fd, b"\n")
        elif key == "BACKSPACE":
            os.write(self.fd, b"\x7f")
        elif len(key) == 1:
            os.write(self.fd, key.encode("utf-8"))
        else:
            raise ValueError(
                f"press() expects a single character or "
                f"ENTER/BACKSPACE, got {key!r}."
            )

        self._drain()
        return self.screen

    def close(self):
        """
        Terminates the spawned shell and reaps it so it doesn't linger
        as a zombie. Order matters: closing the pty master fd first
        triggers a SIGHUP to the shell (losing its controlling
        terminal), which most shells treat as "the terminal went
        away, exit" -- more reliable than SIGTERM alone, which some
        shells running inside a pty don't act on immediately. SIGTERM
        is tried next as a fallback, then SIGKILL if it's still
        alive, then waitpid to actually reap it (without this, a
        terminated child stays a zombie until something calls wait on
        it).
        """
        try:
            os.close(self.fd)
        except (OSError, AttributeError):
            pass

        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.kill(self.pid, sig)
            except (ProcessLookupError, AttributeError):
                break

            for _ in range(20):  # up to ~1s per signal
                try:
                    reaped_pid, _ = os.waitpid(self.pid, os.WNOHANG)
                except (ChildProcessError, AttributeError):
                    return
                if reaped_pid == self.pid:
                    return
                time.sleep(0.05)
        else:
            # Exhausted both signals without confirming exit -- still
            # attempt a final blocking reap so we don't leave a zombie
            # even if escalation logic above missed something.
            try:
                os.waitpid(self.pid, 0)
            except (ChildProcessError, AttributeError):
                pass

    def __del__(self):
        self.close()


def default_terminal_world(**kwargs):
    """
    Picks PtyTerminalWorld when a real pty can actually be spawned,
    falling back to SimulatedTerminalWorld otherwise -- same shape as
    StudentLM falling back to its stub when no model is reachable.
    Used by motor_cortex.MotorCortex's default construction.
    """
    try:
        return PtyTerminalWorld(**kwargs)
    except (OSError, AttributeError):
        # AttributeError covers platforms without the `pty` module's
        # full API (non-Unix); OSError covers fork/exec failures.
        return SimulatedTerminalWorld()


# Backward-compat alias: earlier code referred to the simulation as
# just "TerminalWorld". Keep working without forcing every caller to
# pick an implementation explicitly.
TerminalWorld = SimulatedTerminalWorld
