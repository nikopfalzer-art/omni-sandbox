# Running OMNI in Docker

## Build & start

```bash
docker compose up -d --build
```

This builds the image (code only — `agent.py`, `run.py`, the skill/
manager modules, and the `tests/` fixtures) and starts the container
with `restart: unless-stopped`. All state — `goals/`, `tasks/`,
`workspace/`, `completed.txt`, `memory.jsonl` — lives on the named
volume `omni_state`, mounted at `/app/state`, and survives container
restarts, crashes, and image rebuilds.

## First boot: seed a goal

A fresh volume has no `goals/` files, so OMNI will idle
("No goals remaining. OMNI idle.") until you give it one:

```bash
docker exec omni sh -c 'echo "Learn Python" > /app/state/goals/goal_001.txt'
```

Add more goals the same way (`goal_002.txt`, etc.), or in any order —
`goal_manager.py` processes them by filename sort order and skips
anything already listed in `goals/completed.txt`.

## Watching it run

```bash
docker compose logs -f omni
```

## Inspecting state

```bash
docker exec omni cat /app/state/memory.jsonl
docker exec omni ls /app/state/goals
docker exec omni cat /app/state/goals/completed.txt
```

## Resetting state (start over)

```bash
docker compose down
docker volume rm omni_state
docker compose up -d
```

## Resource limits

The container is capped at 1 CPU / 512MB via `docker-compose.yml`.
Adjust under `deploy.resources.limits` if needed.

## Known limitation (Phase 3 territory)

`planner.py` only knows how to generate tasks for a fixed set of
hardcoded goal names ("Learn Python", "Learn Testing", "Learn
Automation", "Learn Generic Coding"). If OMNI's own reflection
suggests a new goal (e.g. "Learn Multi-File Programs") and you let
it write that goal file, `run.py` will find no tasks for it and
report "No tasks available." This is expected until the planner is
LLM-driven instead of hardcoded.
