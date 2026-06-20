"""
=============================================================================
MOTOR CORTEX & STUDENT LOOP: Complete System Architecture
=============================================================================

QUICK START:
    from organs.motor import MotorCortex
    from worlds import TerminalWorld
    from llms.student_lm import StudentLM

    motor = MotorCortex()
    world = TerminalWorld(sandbox_dir="/tmp")
    student = StudentLM(verbose=True)

    # Main loop
    for step in range(20):
        screen = world.get_screen()               # Organism's vision
        action = student.think(screen, goal)      # LM thinking
        motor.press(action["key"])                # Motor action
        result = world.keypress(action["key"])    # World response

=============================================================================
ARCHITECTURE
=============================================================================

LAYER 1: ORGANISM VISION (Phase 3)
├─ TerminalWorld.get_screen()
│  └─ Returns: "$ ls\nhello.py\nnotes.txt\n$ "
│     This is what the organism "sees"

LAYER 2: MOTOR CONTROL (Phase 1)
├─ organs/motor/
│  ├─ MotorCortex: Records all keypresses to history
│  ├─ KeyPress: Dataclass for motor actions
│  └─ MotorState: Tracks current command state
│
├─ Action Vocabulary (KEYS):
│  ├─ Letters: a-z
│  ├─ Numbers: 0-9
│  └─ Special: SPACE, ENTER, BACKSPACE, TAB, DELETE, ARROW KEYS

LAYER 3: WORLD SIMULATION (Phase 2)
├─ worlds/terminal_world.py
│  ├─ Processes keypresses (build command line)
│  ├─ Executes commands via subprocess.run()
│  ├─ Captures stdout/stderr
│  └─ Maintains screen buffer history

LAYER 4: STUDENT LM (Phase 4)
├─ llms/student_lm.py
│  ├─ StudentLM.think(screen, goal)
│  │  └─ Observes screen
│  │  └─ Generates keypress action
│  │
│  ├─ Internal flow:
│  │  1. Build prompt: "Screen: {screen}\nGoal: {goal}"
│  │  2. Call LLM: _call_llm(prompt) [currently rule-based stub]
│  │  3. Parse response: {"action": "keypress", "key": "X"}
│  │  4. Record thought: StudentThought(screen, goal, reasoning, key)

=============================================================================
LEARNING LOOP
=============================================================================

    Screen              Student            Motor             World
    ──────              ───────            ─────             ─────
      │                   │                  │                 │
      │ get_screen()      │                  │                 │
      ├──────────────────>│                  │                 │
      │                   │                  │                 │
      │                   │ think(screen)    │                 │
      │                   ├────────┐         │                 │
      │                   │ reason │         │                 │
      │                   └────────┘         │                 │
      │                   │                  │                 │
      │                   │ returns action   │                 │
      │                   ├─────────────────>│                 │
      │                   │                  │ press(key)      │
      │                   │                  ├────────────────>│
      │                   │                  │                 │
      │                   │                  │                 │
      │                   │                  │ keypress()      │
      │                   │                  │ execute cmd?    │
      │                   │                  │<────────────────┤
      │<──────────────────────────────────────│ get_screen()    │

=============================================================================
EXAMPLE: "List files" Goal
=============================================================================

Step 1: Student sees blank screen
  Screen:     "$ "
  Student:    "I need to type 'ls' to list files"
  Action:     {"action": "keypress", "key": "l"}
  World:      Current line becomes "l"

Step 2: Student sees "l" typed
  Screen:     "$ l"
  Student:    "I need to complete the 'ls' command"
  Action:     {"action": "keypress", "key": "s"}
  World:      Current line becomes "ls"

Step 3: Student sees "ls" typed
  Screen:     "$ ls"
  Student:    "The command is ready, let me execute it"
  Action:     {"action": "keypress", "key": "ENTER"}
  World:      Executes: subprocess.run("ls", ...)
              Output: ["config.json", "hello.py", "notes.txt"]

Step 4+: Goal achieved
  Screen:     "$ ls\nconfig.json\nhello.py\nnotes.txt\n$ "
              Loop continues for next goal...

=============================================================================
FILE STRUCTURE
=============================================================================

organs/motor/
├── __init__.py          → Exports MotorCortex, KeyPress, MotorState
├── cortex.py            → MotorCortex class (records keypresses)
├── actions.py           → KEYS vocabulary, KeyPress dataclass
└── state.py             → MotorState dataclass

worlds/
├── __init__.py          → Exports TerminalWorld
└── terminal_world.py    → TerminalWorld (shell simulator)

llms/
├── student_lm.py        → StudentLM class (new Phase 4)
├── student_prompt.md    → [empty - for future use]
├── student_schema.json  → [empty - for future use]
└── ... (mentor files)

tests/
├── test_motor_world.py      → Phase 1 & 2 unit tests
├── test_student_loop.py     → Phase 3 & 4 detailed trace
└── test_phase3_4.py         → Complete integration test

=============================================================================
NEXT INTEGRATION POINTS
=============================================================================

1. VISION INTEGRATION (organs/eyes/)
   - Replace "Screen" with actual visual input
   - StudentLM observes vision instead of text screen
   - Multi-modal reasoning

2. GOAL INTEGRATION (goal_manager.py)
   - StudentLM receives goals from GoalManager
   - Tracks goal completion
   - Updates goal progress

3. LLM INTEGRATION
   - Replace rule-based _call_llm() with real API calls
   - Support: OpenAI, Anthropic, local models
   - Streaming responses
   - Token usage tracking

4. MEMORY INTEGRATION
   - Student remembers previous goals/failures
   - Learning from experience
   - Curriculum progression

5. REFLECTION INTEGRATION
   - Student reflects on actions taken
   - Error analysis
   - Strategy refinement

=============================================================================
"""

if __name__ == "__main__":
    print(__doc__)
