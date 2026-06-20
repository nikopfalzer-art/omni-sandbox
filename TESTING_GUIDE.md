# Vision System Testing Guide

## Phase 1.5: New Features

**1. Model Promotion** — When candidate wins, automatically promote to v2.pt and update config  
**2. Historical Reports** — Track model lineage: `state/model_history.jsonl`  
**3. Reflection** — Auto-generate insights after promotion: `state/reflections.jsonl`

## Quick Start

### **Run Unit Tests (5 min)**
```bash
python3 test_vision_units.py
```
Tests individual components without GPU training.

### **Run Full Integration Test (5-30 min, GPU-dependent)**
```bash
bash test_vision_system.sh
```
Interactive guide through all components including training.

---

## Component Testing Checklist

### ✅ **1. Model Configuration**
```bash
# Check config loads correctly
python3 -c "
import sys
sys.path.insert(0, 'mentor')
from run_vision_task import load_model_config
config = load_model_config()
print('Version:', config['current_version'])
print('Active:', config['active_model'])
"
```

**Expected:** 
```
Version: 1
Active: digital_text_v1.pt
```

---

### ✅ **2. Task Parsing**
```bash
# Test .txt parsing
python3 -c "
import sys
sys.path.insert(0, 'mentor')
from run_vision_task import parse_task
task = parse_task('tasks/vision_task_001.txt')
print(task)
"

# Test .json parsing
echo '{\"expected\": \"l\", \"observed\": \"1\", \"extra_samples\": 500}' > test.json
python3 -c "
import sys
sys.path.insert(0, 'mentor')
from run_vision_task import parse_task
task = parse_task('test.json')
print(task)
"
```

**Expected:**
```
{'expected': 'l', 'observed': '1', 'extra_samples': 500, 'goal': '...'}
```

---

### ✅ **3. Model Paths**
```bash
python3 -c "
import sys
sys.path.insert(0, 'mentor')
from run_vision_task import get_active_model_path, get_candidate_model_path
print('Active:', get_active_model_path())
print('Candidate:', get_candidate_model_path())
"
```

**Expected:**
```
Active: organs/eyes/models/digital_text/digital_text_v1.pt
Candidate: organs/eyes/models/digital_text/digital_text_candidate.pt
```

---

### ✅ **4. Model Loading**
```bash
python3 -c "
import sys
sys.path.insert(0, 'organs/eyes')
from read_word_lib import load_model
model, classes = load_model()
print('Classes:', len(classes))
print('Sample:', classes[:5])
"
```

**Expected:**
```
Classes: 62
Sample: ['0', '1', '2', '3', '4']
```

---

### ✅ **5. Training with Custom Output**
```bash
# Verify training script accepts output name
python3 organs/eyes/train_digital_text.py digital_text_test.pt
```

**Expected:** 
```
Saved digital_text eye to digital_text_test.pt.
```

Files created:
- `organs/eyes/models/digital_text/digital_text_test.pt`
- `organs/eyes/models/digital_text/classes.txt`

---

### ✅ **6. Benchmark Comparison**
```bash
# Compare two models
python3 organs/eyes/benchmark_compare.py \
  organs/eyes/models/digital_text/digital_text_v1.pt \
  organs/eyes/models/digital_text/digital_text_v1.pt
```

**Expected:**
```json
{
  "active": {
    "letter_accuracy": 75.0,
    "word_accuracy": 50.0,
    "words_correct": 3,
    "total_words": 6
  },
  "candidate": {
    "letter_accuracy": 75.0,
    "word_accuracy": 50.0,
    "words_correct": 3,
    "total_words": 6
  },
  "winner": "tie",
  "improvement": 0.0
}
```

---

### ✅ **7. Full Vision Task (Main Integration Test)**
```bash
# Run complete pipeline
python3 mentor/run_vision_task.py tasks/vision_task_001.txt
```

**Pipeline:**
1. Generate 500 'l' samples
2. Generate 500 '1' samples  
3. Train candidate model
4. Benchmark: compare active vs candidate
5. **Promote decision:**
   - ✓ If candidate wins → `digital_text_v2.pt`
   - ✗ If candidate loses → reject
   - ← If tie → keep active
6. Store report to `state/vision_reports.jsonl`

**Expected output:**
```
Generate samples → Generate samples
Train candidate model
Benchmark comparison: Active: 75% | Candidate: 82%
✓ PROMOTE: Candidate wins!
New active model: digital_text_v2.pt
```

**Files created:**
- `state/vision_reports.jsonl` (structured report)
- `organs/eyes/model_config.json` (updated config)
- `organs/eyes/models/digital_text/digital_text_v2.pt` (promoted model)

---

### ✅ **8. Report Review**
```bash
# After running vision tasks, review reports
python3 mentor/review_reports.py
```

**Expected:**
```
Found 2 vision reports
Tracking 1 confusion pairs

Pair: 'l' → '1'
  Reports: 2
  ✓ SUCCESS: 4→1
  Reflection: Additional samples helped distinguish 'l' from '1' (4→1).

Stored 1 reflections
```

**Output:**
- Appends to `state/reflections.jsonl`

---

## Testing Workflow

### **For Development (Fast - 5 min)**
```bash
# 1. Run unit tests
python3 test_vision_units.py

# 2. Check configs
python3 -c "import sys; sys.path.insert(0, 'mentor'); from run_vision_task import load_model_config; print(load_model_config())"

# 3. Verify parsing works
python3 -c "import sys; sys.path.insert(0, 'mentor'); from run_vision_task import parse_task; print(parse_task('tasks/vision_task_001.txt'))"
```

### **For Integration Testing (Full - 10-30 min)**
```bash
# Run the full interactive test
bash test_vision_system.sh
```

### **For Production Use**
```bash
# Run a single vision task
python3 mentor/run_vision_task.py tasks/vision_task_001.txt

# Then review results
python3 mentor/review_reports.py

# Check what model is active
cat organs/eyes/model_config.json | python3 -m json.tool
```

---

## Verification Checklist

After running tests, verify:

- [ ] `organs/eyes/model_config.json` exists and is valid JSON
- [ ] `state/vision_reports.jsonl` has entries with correct schema
- [ ] `state/reflections.jsonl` has entries if 2+ reports exist  
- [ ] `state/model_history.jsonl` tracks version promotions (after successful candidate)
- [ ] `organs/eyes/models/digital_text/digital_text_v*.pt` files versioned correctly
- [ ] Model comparison shows improvement or rejection decision
- [ ] Promotion logic: `v1 → v2 → v3` as candidates win
- [ ] Reflection text stored after promotion
- [ ] Model history shows parent version and reason

---

## Expected Files After Testing

```
organs/eyes/
├── model_config.json          ← active model config
├── models/digital_text/
│   ├── digital_text_v1.pt     ← initial
│   ├── digital_text_v2.pt     ← promoted candidate
│   ├── digital_text_candidate.pt ← temp (deleted on promote)
│   └── classes.txt

state/
├── vision_reports.jsonl       ← confusion pair reports
├── vision_errors.jsonl        ← character errors
├── reflections.jsonl          ← mentor reflections
└── model_history.jsonl        ← version lineage with metadata
```

---

## Troubleshooting

### Model not found
```bash
ls organs/eyes/models/digital_text/
```
Should show `.pt` files. If empty, run training first.

### Benchmark comparison fails
```bash
# Check if benchmark images exist
ls organs/eyes/benchmarks/
```
Should have: `print.png`, `hello.png`, `world.png`, `class.png`, `return.png`, `import.png`

### Report not stored
```bash
# Verify state directory
mkdir -p state/
# Run task again
python3 mentor/run_vision_task.py tasks/vision_task_001.txt
# Check report
cat state/vision_reports.jsonl | head -1 | python3 -m json.tool
```

### Promotion not happening
```bash
# Check benchmark output
python3 organs/eyes/benchmark_compare.py \
  organs/eyes/models/digital_text/digital_text_v1.pt \
  organs/eyes/models/digital_text/digital_text_candidate.pt
# Look for "winner" field in output
```
