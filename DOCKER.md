# Tier 2: Docker World

## Why

Right now the organism (`agent.py` -> `run.py` -> `StudentLM`) writes
files directly onto whatever machine it's running on. That's fine while
every generated task is `print("hello")`, but the whole point of this
project is that the organism's *own curriculum* decides what code it
writes next. Nothing should depend on every generated task being safe
by inspection forever.

Docker's job here isn't sophistication, it's a wall. The organism gets
a habitat it can't climb out of.

## Layout

```
docker/
├── Dockerfile          <- builds the image: code only, no state
└── docker-compose.yml  <- wires up the habitat volumes + resource limits
```

Inside the container, `/app` mirrors this repo's root (`agent.py`,
`run.py`, `skill_manager.py`, `curriculum.py`, `config.py`, ...), copied
in at build time. Six subdirectories are **not** baked into the image —
they're named Docker volumes mounted at runtime:

| Path             | Volume               | Contents                                            |
|------------------|-----------------------|------------------------------------------------------|
| `/app/state/`    | `organism_state`      | `skills.jsonl`, `observations.jsonl`, `reflections.jsonl`, `requests.jsonl` |
| `/app/goals/`    | `organism_goals`      | `goal_NNN.txt`, `completed.txt`                       |
| `/app/tasks/`    | `organism_tasks`      | `<goal>_NNN.txt`, `completed.txt`                     |
| `/app/workspace/`| `organism_workspace`  | generated `.py` files (the **only** place code execution touches) |
| `/app/lessons/`  | `organism_lessons`    | reserved for future multi-task lesson plans           |
| `/app/logs/`     | `organism_logs`       | reserved for redirected agent stdout                  |

`config.py` already resolves all of these relative to its own location
(`ROOT = Path(__file__).resolve().parent`), so nothing in the Tier 0/1
code needed to change to run inside this layout — the same `config.py`
constants just happen to resolve under `/app` instead of the repo root.

## What containment actually buys you

- **Code is read-only at runtime.** The image is built once from this
  repo; nothing under `/app/*.py` is volume-mounted, so a task that
  writes to `../skill_manager.py` or `../agent.py` is writing into a
  layer that doesn't persist and isn't even writable by the `omni`
  user the container runs as.
- **No network.** `network_mode: none` in compose. The agent loop and
  the agent loop and StudentLM don't need it; if a future skill genuinely does, that's a
  deliberate compose change, not a default.
- **Resource caps.** `mem_limit`, `cpus`, and `pids_limit` bound a
  runaway loop (e.g. a generated task that forks or busy-loops) instead
  of letting it take down the host.
- **Workspace isolation.** Generated code is written to and executed
  from `workspace/` only (see `student_lm.py`'s `WORKSPACE_DIR` usage,
  unchanged). Even with full read/write inside the container, the
  blast radius of a bad generated script is one volume you can
  `docker volume rm` and recreate.

This is not a security sandbox against an adversarial model — it's a
guard rail against a curriculum-driven agent generating something dumb
or buggy. Don't run this with secrets mounted in, and don't relax
`network_mode: none` without thinking about why.

## Mentor messaging rule

The design goal for the "mentor" layer — `mentor_analyzer.py`'s
`MentorAnalyzer`, now the organism's single mentor brain
(`capability_monitor.py`'s `CapabilityMonitor` is retired, see its
module docstring), surfaced via the `MENTOR ANALYSIS` /
`THOUGHT` / `REFLECTION` / `SKILLS` blocks `agent.py` prints each
cycle, and — as of the second Tier 1.5 pass — actually injected into
`student_lm.StudentLM`'s attempt via a rendered natural-language
`MENTOR:` message (see `MentorAnalyzer.to_message()` and `run.py`) — is:

> **The mentor observes and points. It does not write code.**

Concretely:

- Allowed: `"Focus on file operations."` / `"You frequently fail tasks
  involving append_file."` / surfacing which skill has the lowest
  mastery (`skill_manager.weakest_skill()`) / a structured
  `{"problem", "cause", "confidence", "recommendation"}` report where
  `recommendation` is always one of `"introduce"`, `"practice"`, or
  `"continue"` / the rendered text form of that report, which always
  ends with the literal lines `"Do not provide code."` /
  `"Do not provide solutions."` (see `mentor_analyzer.MENTOR_GUARDRAIL`).
- Forbidden: emitting actual Python, even a one-liner like
  `with open(...)`, as part of a hint, capability request, rendered
  message, or recommendation.

Nothing in this repo currently violates this — `MentorAnalyzer` only
ever returns that four-field report shape or its rendered-text form
(never a code string), `student_lm.StudentLM`'s use of the message is
a small bounded probability nudge on top of mastery (see
`MENTOR_MESSAGE_BONUS` in `student_lm.py`) rather than the message
ever becoming the answer, and `curriculum.py` only ever picks *which*
skill to practice, never *how* to write the solution. As the mentor
logic grows (especially once a real model sits behind
`llms.student_qwen.StudentQwen.think()`, see "Keypress-level student"
below), keep new code paths to that same shape. If a future mentor
module is tempted to template out a code snippet "just this once,"
that's the line described in the original design notes, and it should
stop there.

## Keypress-level student (Phase 1/2 scaffolding)

A second, lower-level student loop, separate from `StudentLM`'s
whole-file attempts: `llms/student_qwen.py`'s `StudentQwen` decides
one keystroke at a time given only a screen and a goal, driven by
`motor_cortex.py`'s `MotorCortex` against `terminal_world.py`'s
`PtyTerminalWorld` -- a real shell spawned via `pty.fork()`, rooted in
`WORKSPACE_DIR` (same confinement boundary as `StudentLM`'s file
attempts). Falls back to `SimulatedTerminalWorld` (canned `ls`/`pwd`
responses, no real process) automatically if a pty can't be spawned;
tests use the simulation explicitly for determinism.

This is its own strict information-hiding boundary, separate from
(but in the same spirit as) the Docker containment described above:

> **StudentQwen should only know about the screen and its goal.**
> Not `TerminalWorld`. Not `MotorCortex`. Not the filesystem.

`llms/student_qwen.py` imports nothing from `terminal_world.py` or
`motor_cortex.py` — `test_motor_cortex.py` checks this structurally
(via `ast`, not just a docstring promise) so a future edit can't
silently violate it. `MotorCortex` is the only module that imports
both `StudentQwen` and `TerminalWorld`; everything upstream only ever
sees plain `(screen, goal) -> {"thought", "key"}`.

This loop is not yet unified with `SkillManager`/`curriculum.py` --
keypress-level practice doesn't currently feed mastery tracking the
way `StudentLM`'s file-writing attempts do. See "Open items" in
`README_TIER1_TIER2.md`'s Tier 1.5 section.

## Running

```bash
docker compose -f docker/docker-compose.yml up --build
```

First run will be quiet for a few seconds while goals/tasks/state are
empty — `agent.py` boots, `curriculum.py` finds the weakest skill (all
tied at 0.0 the very first time), and the loop starts.

To watch what it's doing without attaching:

```bash
docker logs -f omni-organism
```

To peek at learned mastery without entering the container:

```bash
docker compose -f docker/docker-compose.yml run --rm organism \
    cat /app/state/skills.jsonl
```

To reset the organism entirely (wipe all learned mastery, goals,
tasks, generated code):

```bash
docker compose -f docker/docker-compose.yml down -v
```

## Running with a real model (Ollama)

`llms/student_model.py`'s `StudentModel` talks to Ollama, not a hosted
API -- no key needed. `docker-compose.yml` now runs Ollama as a
sibling service (`ollama`) on a shared `omni-net` bridge network; the
`organism` service finds it via `OLLAMA_HOST=http://ollama:11434`.

```bash
docker compose -f docker/docker-compose.yml up -d ollama
docker compose -f docker/docker-compose.yml exec ollama ollama pull qwen2.5-coder
docker compose -f docker/docker-compose.yml up organism
```

Outside Docker, just run `ollama serve` locally (default
`http://localhost:11434`, which is `StudentModel`'s default too) and
`python3 run.py` / `python3 agent.py` directly -- no compose needed.

If Ollama isn't reachable (not running, model not pulled), `StudentLM`
silently falls back to its mastery-weighted stub coin-flip rather than
crashing -- see `student_lm.py`'s docstring. Worth checking
`workspace/` once in a while to confirm real model output is actually
landing there.

## Known limitation

This Dockerfile/compose pair covers the Tier 0/1 coding-task agent
(`agent.py`/`run.py`). The vision subsystem
(`run_vision_task.py`, `generate_digital_text_dataset.py`,
`organs/eyes/...`) is not containerized here — it needs GPU access,
`torch`/`PIL`, and a much larger image, which is a separate piece of
work. The `vision.digital_text` skill mastery it writes flows into the
*same* `state/skills.jsonl` format described above, so once that
subsystem gets its own container, pointing its `state/` volume at the
same `organism_state` volume (or syncing the file) is enough to keep
mastery tracking unified across both containers — no schema change
needed.
