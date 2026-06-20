# Tier 1 + Tier 2 Implementation Notes

What changed, what to read first, and what's still open.

## Tier 1: Skill Mastery + Curriculum (replaces the static planner)

**New files:**
- `skill_manager.py` — `SkillManager`. Append-only mastery log
  (`state/skills.jsonl`). Two event shapes:
  - `{"skill", "success"}` — discrete pass/fail, step up/down by a
    fixed amount (`MASTERY_SUCCESS_STEP` / `MASTERY_FAILURE_STEP` in
    `config.py`). Used by the coding agent (`run.py`).
  - `{"skill", "mastery"}` — a directly observed continuous value,
    blended in via EMA (`MASTERY_EMA_ALPHA`). Used by the vision
    benchmark hook in `run_vision_task.py`.

  Mastery is never stored directly — `mastery_map()` replays the whole
  log every time. That's deliberately the same append-only-log pattern
  `memory.py` and `reflection.py` already use elsewhere in this
  codebase, just applied to skill scores.

- `curriculum.py` — `Curriculum`. Replaces `planner.py`. Given a
  domain (`"coding"` or `"vision"`), asks `SkillManager.weakest_skill()`
  for the lowest-mastery tracked skill below `MASTERY_TARGET` and turns
  it into a goal (`"Practice: coding.write_file"`) + one task prompt,
  looked up from `config.SKILL_TREE`. Also keeps the
  `goal_completed`/`complete_goal` interface `planner.py` had, so
  `run.py`/`agent.py` didn't need structural changes beyond the import
  swap.

**Changed files:**
- `config.py` — added `SKILL_TREE` (skill -> filename/output template),
  `SKILLS_FILE`, and the mastery-dynamics constants mentioned above.
- `goal_manager.py` — added `ensure_curriculum_goal(curriculum)`: if the
  goal queue is empty, ask the curriculum for the weakest skill and
  enqueue it. The underlying file-backed goal queue is unchanged.
- `run.py` — imports `Curriculum`/`SkillManager` instead of `Planner`.
  After every task attempt, derives which skill the current goal
  represents (`curriculum.skill_for_goal(goal)`) and calls
  `skill_manager.record(skill, success=...)`. Prints a `SKILL:` line
  with the updated mastery.
- `agent.py` — same import swap. Drops the old
  `reflection.suggest_goal()` call (a hardcoded "3 successes -> new
  goal" rule) in favor of `goal_manager.ensure_curriculum_goal()`
  (already called inside `run.py`, but also called here so the
  THOUGHT/REFLECTION printout reflects the goal about to run). Adds a
  `SKILLS:` block printing the full mastery table every cycle —
  this is where `vision.digital_text` mastery shows up alongside the
  coding skills once `run_vision_task.py` has written to it.
- `reflection.py` — removed `suggest_goal()` (dead code now that
  curriculum drives goal selection from real mastery data instead of a
  success counter). `reflect()` (the qualitative summary text) is
  unchanged and still used by `agent.py`.
- `task_manager.py` — two fixes surfaced by Tier 1's faster goal churn:
  1. `next_task()`/`tasks_for_goal()` were globbing `*.txt` in
     `tasks_dir`, which also matches `completed.txt` itself — so the
     log file could get picked up as a "task," executed (vacuously,
     since nothing handles it), and appended to itself. Fixed by
     excluding `self.completed_file` from both globs.
  2. Added a public `goal_prefix()` wrapping the existing
     `_goal_prefix()`, so `run.py` doesn't duplicate the sanitization
     logic inline (goal text now contains `:` and `.`, e.g.
     `"Practice: coding.write_file"`, which needed more thorough
     escaping than the original space-only replace).
- `run_vision_task.py` — after every benchmark comparison (win, lose,
  or tie), records `vision.digital_text` mastery into
  `state/skills.jsonl` via `SkillManager.record_mastery()`, using
  whichever accuracy ends up active (candidate's if promoted,
  otherwise the existing active model's). This is the vision/Tier-1
  integration point — no other vision file needed changes, since
  `review_reports.py`, `analyze_vision.py`, etc. operate on the
  confusion-pair reports, which are a separate, complementary signal.
- `planner.py` — left in the repo but no longer imported anywhere;
  marked deprecated with a docstring pointing at `curriculum.py`.

**Not changed:** `memory.py`, `thoughts.py`, `capability_monitor.py`,
`sandbox.py`, `code_skill.py`, `skills.py`, `state_utils.py` — none of
these needed to know about skills/curriculum.

### A note on the skill tree shape

`config.SKILL_TREE` is currently flat (`"coding.write_file"`) rather
than a real nested tree object, because every consumer
(`weakest_skill`, `mastery_map`, the curriculum's `next_lesson`) only
ever needs "all skills under this domain prefix" or "this exact skill,"
both of which a dotted-string convention handles without extra
machinery. If you want actual tree traversal later (e.g. "mastery of
`file_io` as an aggregate of its children"), that's a `mastery_map()`
change, not a `SkillManager` rewrite — the log format already supports
it.

## Tier 2: Docker World (layout + docs only — not build-tested here)

**New files:**
- `docker/Dockerfile` — code copied in at build time (read-only at
  runtime), six runtime directories created and chowned to a non-root
  `omni` user, `CMD ["python3", "agent.py"]`.
- `docker/docker-compose.yml` — one `organism` service. Named volumes
  for `state/`, `goals/`, `tasks/`, `workspace/`, `lessons/`, `logs/`.
  `network_mode: none`, plus `mem_limit`/`cpus`/`pids_limit` caps.
- `.dockerignore` — keeps runtime state and vision model/dataset
  directories out of the image.
- `DOCKER.md` — layout table, what the containment actually buys you,
  the mentor-messaging rule from the original design notes ("observes
  and points, never writes code"), run/inspect/reset commands, and an
  explicit note that the vision subsystem isn't containerized by this
  Dockerfile (different runtime deps — torch/PIL, possibly GPU — and
  out of scope here), but that its skill-mastery output already lands
  in the same `state/skills.jsonl` format so unifying it later is a
  volume-pointing problem, not a schema problem.

Per your scoping answer, this tier is **not build/run-tested** — there's
no Docker daemon in this environment. Treat the Dockerfile and compose
file as a solid first draft: directory ownership, volume layout, and
resource limits are right in principle, but actually building the
image and confirming `agent.py` runs cleanly as the non-root `omni`
user (file permission edge cases are the likeliest snag) needs a real
Docker host.

## What I tested

Everything in Tier 1 was run for real in this sandbox (no Docker
available, so this is plain `python3`, not containerized):

- `run.py` across many consecutive invocations — confirmed the
  curriculum correctly walks from weakest to next-weakest skill,
  re-practices a skill after a failure, and saturates a skill's
  mastery to 1.0 after enough successes so it stops being selected.
- `agent.py` for one full loop cycle (THOUGHT/REFLECTION/SKILLS
  printout, subprocess call into `run.py`, cycle completion).
- `skill_manager.py` directly: success/failure stepping, EMA blending
  for direct-mastery events, domain filtering (`weakest_skill(domain=
  "vision")` vs `"coding"`), and the all-mastered idle case.
- The `task_manager.py` `completed.txt`-as-task bug — found via this
  testing, fixed, and re-verified clean across a fresh run.
- Simulated a `vision.digital_text` mastery write and confirmed it
  shows up in `SkillManager.summary()` and `agent.py`'s `SKILLS:`
  block alongside coding skills, without needing the real vision
  training pipeline (which needs GPU/torch this environment doesn't
  have).

## Open items / suggestions for next pass

- The three independent reflection writers flagged earlier
  (`reflection.py`, `review_reports.py`, `run_vision_task.py`'s
  `store_reflection`, `vision_reflection.py`) still have inconsistent
  record shapes in `state/reflections.jsonl`. Not touched here since it
  wasn't part of Tier 1/2, but worth unifying before anything reads
  that file back in.
- `Curriculum.next_lesson()` currently produces exactly one task per
  lesson. The design notes' example curriculum ("Read 10 text files")
  implies repetition scaling by mastery level — straightforward to add
  as a multiplier in `next_lesson()` without touching `SkillManager`.
- Tier 2's resource limits (`mem_limit: 512m`, `cpus: "1.0"`) are
  guesses; tune against whatever the real workload turns out to need,
  especially once/if vision training gets containerized alongside it.

---

## Tier 1.5: Skill Diagnostics + MentorAnalyzer + StudentLM

Inserted between Tier 1 and Tier 2, per request. Three pieces:

### 1. Skill diagnostics (`skill_manager.py`)

`SkillManager` already had every event needed for this — `record()`
appends `{"skill", "success"}` events, and mastery was always derived
by replaying them. Diagnostics is the same replay, tallying counts
instead of a blended score:

- `diagnostics_map()` — `{skill: {"attempts", "successes", "failures"}}`
  for every tracked skill.
- `diagnostics_for(skill)` — same, for one skill.
- `diagnostics()` — the combined view the design note asked for: a
  list of `{"skill", "attempts", "successes", "failures", "mastery"}`
  dicts, one per skill.

No schema change to the event log was needed — `{"skill", "mastery"}`
events (vision's direct-mastery readings) are deliberately *not*
counted as attempts, since a benchmark run isn't pass/fail in the same
sense a coding task attempt is.

### 2. MentorAnalyzer (`mentor_analyzer.py`)

New module, **alongside** `capability_monitor.py` (kept as-is, per
your answer) rather than replacing it. `CapabilityMonitor` is a cheap,
narrow scan of the last N memory strings for one specific pattern.
`MentorAnalyzer.analyze(domain=...)` is the richer version: it reasons
over full per-skill diagnostics and produces

```json
{
  "problem": "coding.read_file",
  "cause": "repeated failure",
  "confidence": 0.91,
  "recommendation": "practice"
}
```

`cause` is one of: `"untested"` (never attempted), `"insufficient
data"` (too few attempts — below `MIN_ATTEMPTS_FOR_PATTERN`, currently
8 — to call it a pattern), `"in progress"` (failure rate under 30%,
just hasn't crossed `MASTERY_TARGET` yet), `"recovering"` (overall
failure rate is high but the most recent attempts are clearly better),
or `"repeated failure"` (enough attempts, still failing often, no
recent turnaround). `recommendation` is always one of `"introduce"`,
`"practice"`, or `"continue"` — **never code**, matching the design
note's "recommendation, not solution" framing and the Tier 2
mentor-messaging rule already documented in `DOCKER.md`.

Wired into `agent.py`: prints a `MENTOR ANALYSIS:` block each cycle
showing `top_problem(domain="coding")`.

One thing worth knowing: with the current mastery step sizes
(`MASTERY_SUCCESS_STEP=0.15`, `MASTERY_FAILURE_STEP=0.05`), a skill
with a low failure rate climbs to the mastery ceiling quickly, so the
`"in progress"` classification is reachable but narrow — most
skills either look like `"repeated failure"`/`"insufficient data"`
(while struggling) or jump straight past target (once they're not).
Verified `_classify()` directly against synthetic diagnostics entries
for all five causes since end-to-end runs rarely linger in the
`"in progress"` band long enough to observe it that way.

### 3. StudentLM (`student_lm.py`)

Replaces `CodeSkill` in `run.py` (`CodeSkill`/`code_skill.py` kept,
marked deprecated, same treatment as `planner.py`). The design note's
observation was correct: `CodeSkill` parsed the task string directly
into the right answer, so it could never actually fail — which made
mastery tracking measure nothing real for any skill it executed.

`StudentLM` still parses the task the same way (there's no real model
in this loop yet to read free text and decide what to do on its own),
but routes the actual code-writing through `_attempt_code()`, which is
explicitly marked as **the seam** for a real model call later. For
now: a mastery-weighted coin flip (`success_chance = 0.15 + 0.8 *
mastery`, so 15%–95%) between writing the correct line and writing one
of four varied wrong attempts (wrong string, leftover debug print,
missing `print()`, unclosed-string syntax error) — varied so a
"genuinely still learning" pattern looks different from "stuck
repeating one mistake," which is exactly the distinction
`MentorAnalyzer` reasons about upstream.

**Bug found and fixed while testing this:** one of the original four
failure modes (`sys.stdout.write(expected)` with no trailing newline)
accidentally produced output that passed the grader anyway once
`.strip()` was applied — so it wasn't actually a failure mode at all,
it just looked like one in the source. Caught by directly executing
each failure-mode string and checking it really fails
`run_output_check`; replaced with a leftover-debug-print mistake that
genuinely produces the wrong stdout.

**Grading was also a real gap, fixed alongside this:** `run.py`'s old
test-file mapping was a hardcoded `if/elif` chain written for Tier 0's
five original goals, and was never extended when Tier 1 added five
more `SKILL_TREE` entries (`open_file`, `read_file`, `write_file`,
`append_file`, `parse_text`). Those five had no matching test file, so
`test_file` stayed `None` and `success = True` unconditionally — i.e.
StudentLM's fallibility was invisible for half the skill tree; it
could write garbage to `open_file.py` and still get marked SUCCESS.
Fixed by adding `sandbox.run_output_check(filename, expected_output)`,
which grades generically from `config.SKILL_TREE` (it already has both
`filename` and `output` for every entry) instead of needing a
hand-written fixture per skill. The old `if/elif` chain is kept as a
fallback in `run.py` only for tasks that aren't `SKILL_TREE`-driven.

**A second, more structural bug found and fixed:** once StudentLM
could genuinely fail, long test runs surfaced that the curriculum
would get permanently stuck once every skill had exactly **one**
success. Cause: `curriculum.next_lesson()` produces one task per
lesson, so a single success completes the goal
(`goals/completed.txt`) — but `goal_manager.add_goal()`'s duplicate
check (`all_goal_texts()`) treats any goal text that has *ever*
existed, including completed ones, as already-queued and silently
refuses to write it again. That's correct for Tier 0's one-time
milestone goals (`"Learn Python"`) but wrong for Tier 1.5's repeatable
lessons (`"Practice: coding.open_file"`) — a skill could sit at
mastery 0.15 forever, well below `MASTERY_TARGET=0.8`, and never get
re-queued even though `weakest_skill()` correctly still wanted to pick
it.

Fixed with `GoalManager._reopen_goal()` / `TaskManager
.reopen_tasks_for_goal()`: when `ensure_curriculum_goal()`'s chosen
lesson is for a goal text that's already in `completed_goals()`, it
strips that line back out of `goals/completed.txt` and clears the
matching task from `tasks/completed.txt`, instead of trying (and
failing) to add a duplicate goal file. Verified with a 400-cycle run:
every one of the ten coding skills now climbs from repeated early
failures through multiple practice rounds to above `MASTERY_TARGET`
before the curriculum goes idle, rather than stalling at one success
each.

### What I tested this round

- `diagnostics()`/`diagnostics_for()` against the design note's exact
  27-attempt/5-success example, and directly against a 30-attempt/
  2-success vs 2-attempt/0-success pair to confirm mastery alone can't
  distinguish them but diagnostics can.
- `MentorAnalyzer._classify()` unit-tested directly against synthetic
  entries for all five cause branches (`untested`, `insufficient
  data`, `in progress`, `recovering`, `repeated failure`).
- `MentorAnalyzer.analyze()`/`top_problem()` against a live
  `SkillManager` with mixed attempt histories, confirmed sorting
  (lowest mastery, then highest confidence, first) and domain
  filtering.
- Every `StudentLM._attempt_code()` failure-mode string executed
  directly and confirmed it genuinely fails `run_output_check` (this
  is how the `sys.stdout.write` bug above was caught).
- `run.py` driven for 80 and then 400 consecutive cycles (the latter
  via subprocess to mimic how `agent.py` actually invokes it),
  confirming: real failures occur and are graded correctly for all ten
  `SKILL_TREE` skills (not just the original five), failed tasks
  retry, succeeded-once-but-not-mastered skills get correctly
  re-queued via the reopen fix, and the curriculum reaches a clean
  idle state once every skill crosses `MASTERY_TARGET`.
- `agent.py` for a full cycle with the new `MENTOR ANALYSIS:` block
  and the updated `ensure_curriculum_goal(curriculum,
  task_manager=manager)` signature.

### Open items

- `StudentLM`'s failure-mode list is small and fixed (4 variants). A
  real model behind the `_attempt_code()` seam would presumably fail
  in much more varied and task-specific ways; nothing here depends on
  the current 4 staying exactly as they are.
- `MentorAnalyzer` and `CapabilityMonitor` still read from two
  different sources (full diagnostics vs. a window of recent memory
  strings) and aren't reconciled into one signal anywhere — `agent.py`
  just prints both. If they ever disagree (e.g. CapabilityMonitor's
  narrow window says "fine" while MentorAnalyzer's full history says
  "repeated failure"), nothing currently arbitrates between them.
- The three inconsistent reflection writers flagged in the original
  Tier 1/2 pass are still unreconciled; unrelated to this round's
  scope but worth bundling into whichever pass touches reflections
  next.

---

## Tier 1.5, second pass: Mentor-as-influence + keypress-level student

Two pieces, per request: (1) retire `CapabilityMonitor`, make
`MentorAnalyzer` the single mentor brain, and actually inject its
output into the student rather than just logging it; (2) scaffold the
`StudentQwen` / `TerminalWorld` / `MotorCortex` keypress loop described
in the design note (no real terminal or model wired up yet — that
infrastructure doesn't exist in this codebase, so this round builds
the interface and a working stub/simulation, not the real thing).

### 1. CapabilityMonitor retired, MentorAnalyzer is the mentor

`capability_monitor.py` is marked retired (same treatment as
`planner.py`/`code_skill.py` — left in place, not deleted, docstring
explains why and points at the replacement). `agent.py` no longer
imports or calls it.

`mentor_analyzer.py` gained `to_message(report)` and `top_message()`,
converting a structured report into exactly the natural-language form
from the design note:

```
MENTOR:

You are struggling with coding.read_file.

You have failed 19 of 24 attempts.

Recommendation:
Practice more file-reading tasks.

Do not provide code.
Do not provide solutions.
```

Wording branches on `cause` (`untested` / `insufficient data` /
`in progress` / `recovering` / `repeated failure`), but the structure
and the final two guardrail lines (`MENTOR_GUARDRAIL` constant) are
always the same regardless of cause or recommendation — they're
literal injected text, not just a docstring promise, so the
"don't write code" constraint travels with the message into whatever
consumes it.

### 2. Mentor message actually injected into StudentLM

`run.py` now computes the mentor report *for the specific skill the
current task is practicing* (not just the global weakest skill --
those can differ) and passes the rendered message into
`StudentLM.execute(task, mentor_message=...)`.

`StudentLM` threads it down to `_attempt_code`, where a relevant
"practice" message gives a small, bounded bonus
(`MENTOR_MESSAGE_BONUS = 0.05`) on top of the existing mastery-based
success chance — capped low and deliberately: the point of "the mentor
influences the student" is that the mentor's note helps somewhat, not
that it becomes the answer. A message about a *different* skill (or no
message at all) contributes nothing — checked by literally testing
whether the skill name appears in the rendered text
(`StudentLM._mentor_bonus`), not assumed.

Confirmed empirically: a 450-cycle run with the mentor bonus active
reached full mastery saturation (all ten `SKILL_TREE` skills above
`MASTERY_TARGET`) at cycle 259, vs. cycle 391 in the prior pass without
it — the bonus is small but measurably real, not just present in text.

`agent.py`'s `MENTOR ANALYSIS:` block (the structured dashboard view)
and `run.py`'s `MENTOR:` block (the actual injected message) are both
present and intentionally not redundant — one's an overview, one's the
mechanism that changes behavior.

### 3. StudentQwen / TerminalWorld / MotorCortex (new)

Three new files implementing the design note's Phase 1/2:

- **`llms/student_qwen.py`** — `StudentQwen.think(screen, goal,
  skills=None, mentor_message=None) -> {"thought": str, "key": str}`.
  A stub (no real model call) that demonstrates the keystroke-by-
  keystroke loop by recognizing one scripted scenario (typing `"ls"`
  one character at a time, then `ENTER`) -- enough to exercise the
  interface, not a general terminal-using policy. The information-
  hiding rule from the design note
  (*"StudentQwen should only know about the screen and its goal"*) is
  enforced as an actual code property, not just a comment:
  `student_qwen.py` has zero imports of `terminal_world` or
  `motor_cortex`, verified by `test_motor_cortex.py` via `ast`
  inspection of the module's real import statements.
- **`terminal_world.py`** — `TerminalWorld`. In-memory single-line
  shell simulation (not a real pty/subprocess -- that's a meaningfully
  bigger piece of work, out of scope this round). Owns the `screen`
  property and a `press(key)` method that **rejects** any key that
  isn't a single character or `ENTER`/`BACKSPACE` -- a runtime
  guarantee, not just a docstring claim, that nothing upstream can
  slip a whole command or code string through as a "keystroke."
- **`motor_cortex.py`** — `MotorCortex`. The only module that imports
  both `StudentQwen` and `TerminalWorld`. `cycle()` does one
  think→press round (matching the design note's per-turn worked
  example exactly); `run_until()` is a convenience wrapper for driving
  several cycles, used by tests/demos.

Verified against the design note's exact worked example
(`test_motor_cortex.py::test_single_cycle_matches_worked_example`):
screen `"$ "` → press `l` → `"$ l"` → press `s` → `"$ ls"` → press
`ENTER` → executes and shows output. Matches turn-for-turn.

**Not done this round, by design:** no real terminal (pty/subprocess),
no real model behind `StudentQwen.think()`, and this loop is **not**
wired into `SkillManager`/`curriculum.py` -- keypress-level practice
doesn't feed mastery tracking yet the way `StudentLM`'s file-writing
attempts do. All three are reasonable next steps but are bigger,
separable pieces of work; building stub versions of them today would
have meant guessing at interfaces that should really be driven by
what a real pty and a real model call actually need.

### What I tested this round

- `MentorAnalyzer.to_message()` against the design note's exact
  19/24-failure example -- output matches near-verbatim (confidence
  0.90 vs. their 0.92, same structure, same guardrail footer).
- `StudentLM._mentor_bonus()` directly: relevant message → bonus
  applied; no message → zero; message about a *different* skill →
  zero (not just assumed relevant because StudentLM only ever gets
  called for the current task's skill).
- `run.py` end-to-end with a hand-seeded `coding.read_file` history
  (5 successes / 19 failures) to force the "repeated failure" mentor
  message and confirm it's actually rendered and passed through.
- Two long runs (200+250 cycles, and a separate 450-cycle run) to
  confirm the full stack -- curriculum, goal-reopening, generic
  grading, mastery, and now mentor-message injection -- still reaches
  clean saturation and idles correctly, and to get an actual cycle-
  count comparison for the mentor bonus's effect size.
- `agent.py` for a full cycle confirming it runs cleanly with
  `CapabilityMonitor` fully removed (no leftover references, no
  import errors).
- `test_motor_cortex.py` (new, 4 checks): the worked-example cycle
  sequence, `TerminalWorld` rejecting multi-character keys,
  `StudentQwen`'s import list structurally excluding
  `terminal_world`/`motor_cortex` (via `ast`, not string search),
  and `think()`'s return shape being exactly `{"thought", "key"}`
  with a single-character-or-ENTER/BACKSPACE key.

### Open items

- `StudentQwen`'s stub only knows one scripted scenario (`ls`). A real
  model behind `think()` would need none of `_stub_think`'s pattern
  matching -- that method exists purely to give the interface
  something to do before a real model is wired in.
- `TerminalWorld` is a simulation, not a real terminal. Swapping in an
  actual pty/subprocess-backed implementation should only require
  changing what `motor_cortex.py` constructs (same `screen` property +
  `press(key)` contract), but the simulation's canned `ls`/`pwd`
  responses obviously don't reflect a real filesystem.
- The keypress loop and the file-writing loop (`StudentLM`) are
  currently two unconnected systems with no shared mastery tracking.
  Unifying them (e.g. a `terminal.*` skill domain feeding the same
  `SkillManager`, the same way `vision.digital_text` already does)
  is a natural next step once `TerminalWorld` is real enough to grade
  outcomes against.
- `MotorCortex.run_until()`'s stall-detection ("stop if the screen
  repeats twice in a row") is a placeholder stopping condition for the
  stub. A real model would need an actual "I'm done" signal rather
  than inferring it from screen text not changing.

---

## Part A: Real model behind StudentLM

Implements the agreed-on plan: raw task text to the model (no more
pre-parsed `expected_output` shown to it), a `memories` parameter,
the "you are a student, mistakes are acceptable" framing, and
`MENTOR_MESSAGE_BONUS` removed entirely now that a real model can read
the mentor message instead of needing a probability hack to act on it.

### New file: `llms/student_model.py`

`StudentModel.generate(task_text, mastery, mentor_message=None,
memories=None) -> str`. Calls the Anthropic API directly (raw
`urllib.request` to `/v1/messages`, no SDK dependency, so this needs
nothing beyond stdlib + an API key). The provider-specific part is
isolated to `_call_model()` — swapping to a different provider means
rewriting that one method; `_build_prompt`, `_extract_code`, and
`generate()`'s signature shouldn't need to change.

**Prompt shape** (`_build_prompt`): raw task text, a "you are a
student, mistakes are acceptable, attempt this using your current
understanding" framing (scaled by mastery — "first time" at low
mastery, "many" at high, via `_mastery_phrase`), a "Recent history"
section built from `memories` (currently just the most recent
`Failed:` events — `Memory.recent()`'s plain-string format, unchanged),
the mentor message verbatim when present, and a final instruction to
respond with code only. `_extract_code` defensively strips markdown
fences if the model adds them despite being asked not to — a real
model fails differently than the stub's four scripted modes, and a
stray ` ``` ` line shouldn't get graded as the student's syntax error
when it isn't.

**Error handling:** no API key, network failure, non-200 response, or
an unparseable response shape all raise `StudentModelError` (a
distinct exception type, not a bare `Exception`) rather than crashing
or returning something fake.

### `student_lm.py` rewritten

- `_attempt_code` no longer receives `expected_output` as something
  the *model* sees — it's still computed by `_parse()` for two
  purposes that have nothing to do with the model's prompt: knowing
  which file to write to disk, and being available for the grader
  (`sandbox.run_output_check`, unchanged) and the stub fallback's
  coin-flip. The model itself only ever receives the raw `task` string.
- `execute()` gained `memories=None`, threaded straight through to the
  model call.
- `StudentLM.__init__` now takes an optional `model=` (defaults to a
  real `StudentModel()`), constructed eagerly but side-effect-free —
  it only actually calls the API inside `generate()`, so building a
  `StudentLM` with no API key configured costs nothing until it's
  actually asked to attempt a task.
- **Fallback, not failure:** if `StudentModel.generate()` raises
  `StudentModelError` (most commonly: no `ANTHROPIC_API_KEY` set),
  `StudentLM._attempt_code` catches it and falls back to the old
  mastery-weighted stub coin-flip (`_stub_attempt`) rather than
  crashing the agent loop. This is deliberate, not just a safety net —
  it's what makes the rest of the system (tests, demos, anyone running
  this without an API key) keep working exactly as before. The stub
  never sees `mentor_message`/`memories` at all now (it has no way to
  honestly act on them), rather than keeping the old probability bump.
- `MENTOR_MESSAGE_BONUS` and `_mentor_bonus()` are gone. The mentor's
  influence is now entirely "better prompt context for a real model,"
  per the agreed design — no more probability hack standing in for it.

### `run.py`

One change: `skill.execute(...)` now also passes
`memories=memory.recent()`, so the model (when configured) gets actual
recent failure history, not just the current task and mentor message.

### What I tested this round

No `ANTHROPIC_API_KEY` is available in this sandbox, so the real model
call itself wasn't exercised end-to-end against the live API — but
every other part of the path was:

- `StudentModel._build_prompt()` directly, with a populated
  `mentor_message` and `memories`, confirming the assembled prompt has
  the right structure: raw task text, "mistakes are acceptable"
  framing, mastery-scaled phrasing, recent-failures section, verbatim
  mentor message, code-only instruction.
- `StudentModel._extract_code()` against plain code, fenced code, and
  fenced code with a conversational preamble — all three normalize to
  the same clean output.
- `StudentModel.generate()` against a deliberately invalid API key,
  confirming it raises `StudentModelError` (got back a real `401
  Unauthorized` from the live API, confirming network egress to
  `api.anthropic.com` works in this environment and the request is
  correctly formed enough to reach the auth check).
- `StudentLM.execute()` with a `StudentModel` configured to fail
  (same invalid key), confirming the fallback to `_stub_attempt`
  produces a normal, gradeable attempt rather than propagating the
  error or crashing.
- 50-cycle and 300-cycle `run.py` runs (no API key set, so exercising
  the fallback path throughout) confirming the rewrite didn't regress
  the existing curriculum/mastery/grading loop — mastery climbed
  normally across all ten skills, no crashes.
- `agent.py` for a full cycle, `test_motor_cortex.py`'s full suite —
  both unaffected by this round's changes, re-run as a sanity check.

### Open items

- **Not yet tested against a live model response.** The prompt and
  parsing logic are solid, but actual model behavior (does a model
  asked to write `open_file.py` actually produce something that opens
  a file vs. just printing "opened" since that satisfies the test) is
  unverified. Worth a real run with a key before trusting the mastery
  numbers it produces.
- `_format_memories` only surfaces `Failed:` events, capped at the
  last 5. If `Memory.recent()`'s format ever changes (it's currently
  the plain strings from `memory.py`'s `recent()`), this parsing
  breaks silently rather than erroring — worth a more structured
  memory format eventually if this becomes load-bearing.
- No retry/backoff on transient API errors — a single network hiccup
  currently falls all the way back to the stub for that attempt
  (counted as a real failure against mastery) rather than retrying.
  Reasonable for now, but worth reconsidering once real API costs are
  in play and a retried call is cheaper than a wasted mastery-tracking
  data point.
- Part B (StudentQwen) hasn't been revisited this round — still stub
  + simulation, per the prior pass's "Open items."


---

## Provider swap: Anthropic -> Ollama

`llms/student_model.py`'s `_call_model()` (the one method marked as
the provider-specific seam) was rewritten to call a local Ollama
server's native `/api/chat` instead of the Anthropic API. Nothing else
changed: `_build_prompt`, `_extract_code`, `generate()`'s signature,
and all of `student_lm.py`/`run.py` are untouched -- that's the seam
working as intended.

- No API key: `StudentModel(model=None, host=None)`, reading
  `OLLAMA_MODEL`/`OLLAMA_HOST` env vars (defaults: `qwen2.5-coder` /
  `http://localhost:11434`) or explicit constructor args.
- Errors (server unreachable, model not pulled, bad response shape)
  still raise `StudentModelError`, caught by `StudentLM` the same way
  as before -- falls back to the stub coin-flip rather than crashing.
- `docker/docker-compose.yml` now runs Ollama as a sibling container
  (`ollama` service, shared `omni-net` bridge network,
  `OLLAMA_HOST=http://ollama:11434` set on the `organism` service) --
  matching the original project intent of Ollama as a sibling Docker
  container, rather than the open-internet-egress tradeoff the
  Anthropic version required. `DOCKER.md` has the run commands.

**Tested:** `StudentModel` correctly raises `StudentModelError` with a
helpful message when no Ollama server is reachable (true in this
sandbox); env var and constructor overrides for model/host both work;
`StudentLM`/`run.py` still fall back cleanly end-to-end with no
crashes. **Not tested:** an actual response from a running
Qwen-via-Ollama instance -- no Ollama server in this sandbox, so the
request-building and response-parsing in `_call_model` are verified
structurally but not against live output.

---

## Real TerminalWorld (pty/subprocess)

`terminal_world.py` now has two implementations behind one contract
(`screen`, `press(key)`):

- **`PtyTerminalWorld`** -- a real shell via `pty.fork()`, rooted in
  `WORKSPACE_DIR` (same confinement as `StudentLM`'s file attempts).
  `screen` is the full captured output buffer; `press()` writes one
  key/ENTER/BACKSPACE to the pty and drains available output.
- **`SimulatedTerminalWorld`** -- the original in-memory stand-in
  (canned `ls`/`pwd`), kept for deterministic tests and as a fallback.

`default_terminal_world()` picks the real pty, falling back to the
simulation on `OSError`/`AttributeError` (no usable pty) -- same
fallback shape as `StudentLM`/`StudentModel`. `motor_cortex.py` uses
this by default; `test_motor_cortex.py` constructs
`SimulatedTerminalWorld` explicitly so its assertions stay
deterministic.

**Bug found and fixed:** `StudentQwen`'s stub assumed prompts contain
`"$"` (matching the simulation). Real shells in this sandbox prompt
with `"#"` (root), so the stub never recognized anything as "already
typed" and looped pressing `l` forever against the real pty.
`_typed_so_far` now strips a small set of common prompt characters
(`$#%>`) from the last screen line instead of hardcoding one.
Confirmed fixed against both `PtyTerminalWorld` and
`SimulatedTerminalWorld`.

**Second bug found and fixed:** `close()` sent `SIGTERM` but never
reaped the child, and `SIGTERM` alone didn't reliably kill the shell
inside the pty -- confirmed via `waitpid(..., WNOHANG)` showing the
process still running 2+ seconds after `close()`. Fixed by closing
the master fd first (triggers `SIGHUP`), escalating to `SIGKILL` if
still alive, and reaping with `waitpid` so the process doesn't linger
as a zombie. Confirmed clean termination via `os.kill(pid, 0)` raising
`ProcessLookupError` immediately after `close()`.

**Tested:** all 4 prior `test_motor_cortex.py` checks still pass; a
new test spawns a real shell, runs `echo hi` through the keystroke
loop, and confirms real output reaches `screen` (skips gracefully if
no pty is available rather than failing). Also verified `ls` through
the real pty reflects actual `workspace/` contents, and that the full
`MotorCortex.cycle()` loop (not just direct `world.press()` calls)
produces a correct `l` -> `s` -> `ENTER` -> real `ls` execution
sequence against the live shell.

**Not done:** ANSI escape sequence handling (raw bytes are decoded as
UTF-8 and left in the buffer as-is -- a real interactive program using
cursor movement, colors, etc. would currently show those control
sequences as literal text in `screen` rather than a rendered
terminal); StudentQwen is still a stub (only Part A/StudentLM has a
real model wired in, via Ollama).

---

## StudentQwen wired to a real model (Ollama)

`llms/qwen_model.py` (new) -- same Ollama/no-API-key pattern as
`llms/student_model.py`, but `generate(screen, goal, skills=None,
mentor_message=None)` returns `{"thought": str, "key": str}` instead
of code. One Ollama call per keystroke (not per command), matching
the design note literally: the model sees the current screen, picks
exactly one key, and `StudentQwen.think()` -> `MotorCortex.cycle()`
re-observes the real screen after that key lands before asking again.

The real work was response parsing (`_extract_key`/`_parse_response`):
a model asked for "the single next key" doesn't reliably answer with
just `l` -- it might say `press the letter l`, `'l'`, or ignore the
format entirely. Found and fixed two real bugs while testing this
against synthetic messy responses (no live Ollama in this sandbox, so
tested via direct calls to the parser, not a live model):

- Stripping a leading filler phrase ("press ") once left `"the letter
  l"` unstripped, so `"press the letter l"` resolved to `t` instead of
  `l`. Fixed by looping the strip until nothing more matches.
- An unstructured response with no `KEY:` line (`"I think you should
  press l"`) returned the first character of the whole sentence (`I`)
  instead of the actual intended key. Fixed by searching for a quoted
  character or the word right after "press" instead of blindly taking
  the first character.

Verified against 9 messy response shapes (clean format, quoted key,
stacked filler phrases, no format at all, a model ignoring
instructions and answering a whole word) -- all resolve to the correct
single key or `ENTER`/`BACKSPACE`; a genuinely unparseable response
falls back to a harmless space character rather than crashing or
guessing wrong.

`StudentQwen` tries `QwenModel` first, falls back to the original stub
pattern-matcher on `QwenModelError` -- same fallback shape as
`StudentLM`/`StudentModel`. Confirmed the fallback fires correctly (no
Ollama server here) and the full `MotorCortex` loop against the real
pty still produces the correct `l -> s -> ENTER` sequence with the new
code path in place. All 5 `test_motor_cortex.py` checks, including the
import-boundary check, still pass (`qwen_model` is an allowed import;
only `terminal_world`/`motor_cortex` are forbidden).

**Not tested:** live response from a running Qwen-via-Ollama instance
-- no server in this sandbox.

**Both StudentLM and StudentQwen now read the same `OLLAMA_MODEL`/
`OLLAMA_HOST` env vars and default model (`qwen2.5-coder`)** -- no
`docker-compose.yml` changes needed; the existing `ollama` sibling
service config from the Part A pass covers both.
