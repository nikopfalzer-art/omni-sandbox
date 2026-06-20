#!/bin/bash
# Vision System Testing Workflow
# Run each section step by step

set -e  # Exit on error

cd /home/Omnissiah/Forge/omni-sandbox

echo "=========================================="
echo "VISION SYSTEM TESTING GUIDE"
echo "=========================================="
echo

# TEST 1: Check initial model config
echo "TEST 1: Model Configuration"
echo "=========================================="
echo "Checking model_config.json..."
cat organs/eyes/model_config.json | python3 -m json.tool
echo

# TEST 2: Verify model paths
echo "TEST 2: Model Paths"
echo "=========================================="
python3 << 'EOF'
import sys
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox/mentor')
from run_vision_task import get_active_model_path, get_candidate_model_path

print(f"Active model:    {get_active_model_path()}")
print(f"Candidate model: {get_candidate_model_path()}")
EOF
echo

# TEST 3: Parse task file
echo "TEST 3: Parse Vision Task"
echo "=========================================="
python3 << 'EOF'
import sys
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox/mentor')
from run_vision_task import parse_task

task = parse_task('tasks/vision_task_001.txt')
print(f"Expected:      {task['expected']}")
print(f"Observed:      {task['observed']}")
print(f"Extra samples: {task['extra_samples']}")
print(f"Goal:          {task['goal']}")
EOF
echo

# TEST 4: Verify model loading
echo "TEST 4: Model Loading"
echo "=========================================="
python3 << 'EOF'
import sys
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox/organs/eyes')
from read_word_lib import load_model

print("Loading default model...")
model, classes = load_model()
print(f"Model type:    {type(model)}")
print(f"Classes count: {len(classes)}")
print(f"First 10 classes: {classes[:10]}")
EOF
echo

# TEST 5: Run complete vision task (SKIP IF NO GPU - takes time)
echo "TEST 5: FULL VISION TASK EXECUTION"
echo "=========================================="
echo "⚠️  WARNING: This will:"
echo "   - Generate 1000 character samples"
echo "   - Train a new model (~2-5 min on GPU, longer on CPU)"
echo "   - Run benchmarks"
echo "   - Possibly promote a new model version"
echo
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    python3 mentor/run_vision_task.py tasks/vision_task_001.txt
else
    echo "Skipped full task execution"
fi
echo

# TEST 6: Check reports
echo "TEST 6: Check Vision Reports"
echo "=========================================="
if [ -f "state/vision_reports.jsonl" ]; then
    echo "Last 3 reports:"
    tail -3 state/vision_reports.jsonl | python3 -m json.tool
else
    echo "⚠️  No reports yet (run TEST 5 first)"
fi
echo

# TEST 7: Run report reviewer
echo "TEST 7: Review Reports"
echo "=========================================="
if [ -f "state/vision_reports.jsonl" ]; then
    echo "Running report reviewer..."
    python3 mentor/review_reports.py
else
    echo "⚠️  No reports to review (run TEST 5 first)"
fi
echo

# TEST 8: Check model config after promotion
echo "TEST 8: Check Model Config After Promotion"
echo "=========================================="
echo "Current model config:"
cat organs/eyes/model_config.json | python3 -m json.tool
echo

# TEST 9: List all versioned models
echo "TEST 9: List Versioned Models"
echo "=========================================="
echo "Models in organs/eyes/models/digital_text/:"
ls -lh organs/eyes/models/digital_text/*.pt 2>/dev/null || echo "No .pt files yet"
echo

echo "=========================================="
echo "TESTING COMPLETE"
echo "=========================================="
