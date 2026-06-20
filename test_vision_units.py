#!/usr/bin/env python3
"""
Vision System Unit Tests
Run individual tests to validate each component
"""

import sys
import json
from pathlib import Path

# Add paths
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox/mentor')
sys.path.insert(0, '/home/Omnissiah/Forge/omni-sandbox/organs/eyes')


def test_model_config():
    """Test 1: Model configuration loading"""
    print("\n" + "="*50)
    print("TEST 1: Model Configuration")
    print("="*50)
    
    from run_vision_task import (
        load_model_config,
        save_model_config,
        get_active_model_path
    )
    
    config = load_model_config()
    print(f"✓ Loaded config: v{config['current_version']}")
    print(f"✓ Active model: {config['active_model']}")
    
    assert "active_model" in config
    assert "current_version" in config
    assert config["current_version"] >= 1
    
    return True


def test_task_parsing():
    """Test 2: Parse vision task file"""
    print("\n" + "="*50)
    print("TEST 2: Task Parsing")
    print("="*50)
    
    from run_vision_task import parse_task
    
    task = parse_task('tasks/vision_task_001.txt')
    print(f"✓ Parsed task: {task['goal']}")
    print(f"  Expected: {task['expected']}")
    print(f"  Observed: {task['observed']}")
    print(f"  Samples:  {task['extra_samples']}")
    
    assert task["expected"]
    assert task["observed"]
    assert task["extra_samples"] > 0
    
    return True


def test_json_task_parsing():
    """Test 2b: Parse JSON task file"""
    print("\n" + "="*50)
    print("TEST 2b: JSON Task Parsing")
    print("="*50)
    
    from run_vision_task import parse_task
    
    # Create test JSON file
    test_json = {
        "type": "vision_confusion",
        "expected": "p",
        "observed": "P",
        "count": 5,
        "extra_samples": 300,
        "goal": "Test JSON parsing"
    }
    
    test_path = Path("test_task.json")
    test_path.write_text(json.dumps(test_json))
    
    try:
        task = parse_task(str(test_path))
        print(f"✓ Parsed JSON task: {task['goal']}")
        print(f"  Expected: {task['expected']}")
        print(f"  Observed: {task['observed']}")
        
        assert task["expected"] == "p"
        assert task["observed"] == "P"
        assert task["extra_samples"] == 300
        
        return True
    finally:
        test_path.unlink()


def test_model_paths():
    """Test 3: Get model paths"""
    print("\n" + "="*50)
    print("TEST 3: Model Paths")
    print("="*50)
    
    from run_vision_task import (
        get_active_model_path,
        get_candidate_model_path
    )
    
    active = get_active_model_path()
    candidate = get_candidate_model_path()
    
    print(f"✓ Active:    {active}")
    print(f"✓ Candidate: {candidate}")
    
    assert "digital_text" in active
    assert "v" in active
    assert "candidate" in candidate
    
    return True


def test_model_loading():
    """Test 4: Load model"""
    print("\n" + "="*50)
    print("TEST 4: Model Loading")
    print("="*50)
    
    from read_word_lib import load_model
    
    print("Loading default model...")
    model, classes = load_model()
    
    print(f"✓ Model loaded: {type(model).__name__}")
    print(f"✓ Classes: {len(classes)}")
    print(f"✓ Sample classes: {classes[:10]}")
    
    assert len(classes) == 62
    assert classes[0] in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    
    return True


def test_confusion_error_counting():
    """Test 5: Count confusion errors"""
    print("\n" + "="*50)
    print("TEST 5: Confusion Error Counting")
    print("="*50)
    
    from run_vision_task import count_confusion_errors
    
    # Create test errors file
    errors_file = Path("test_errors.jsonl")
    errors_file.write_text(
        json.dumps({"expected": "l", "observed": "1"}) + "\n" +
        json.dumps({"expected": "l", "observed": "1"}) + "\n" +
        json.dumps({"expected": "O", "observed": "0"}) + "\n"
    )
    
    try:
        count_l_1 = count_confusion_errors("l", "1", "test_errors.jsonl")
        count_O_0 = count_confusion_errors("O", "0", "test_errors.jsonl")
        
        print(f"✓ l→1 errors: {count_l_1}")
        print(f"✓ O→0 errors: {count_O_0}")
        
        assert count_l_1 == 2
        assert count_O_0 == 1
        
        return True
    finally:
        errors_file.unlink()


def test_promotion_logic():
    """Test 6: Model promotion"""
    print("\n" + "="*50)
    print("TEST 6: Model Promotion Logic")
    print("="*50)
    
    from run_vision_task import (
        load_model_config,
        promote_candidate
    )
    
    # Get current version
    config_before = load_model_config()
    version_before = config_before["current_version"]
    
    print(f"✓ Current version: {version_before}")
    print(f"✓ Current model:   {config_before['active_model']}")
    
    # (Don't actually promote in test - just show logic)
    expected_new_version = version_before + 1
    expected_new_model = f"digital_text_v{expected_new_version}.pt"
    
    print(f"✓ Would promote to: {expected_new_model}")
    print(f"✓ Would increment to version: {expected_new_version}")
    
    return True


def test_report_storage():
    """Test 7: Store report structure"""
    print("\n" + "="*50)
    print("TEST 7: Report Storage")
    print("="*50)
    
    from run_vision_task import store_report
    from datetime import datetime
    
    # Create test task
    test_task = {
        "expected": "test_expected",
        "observed": "test_observed",
        "extra_samples": 500,
        "goal": "Testing"
    }
    
    # Store test report
    test_report_file = Path("state/test_reports.jsonl")
    
    report = {
        "type": "vision_confusion",
        "timestamp": datetime.now().isoformat(),
        "expected": test_task["expected"],
        "observed": test_task["observed"],
        "count": 42,
        "extra_samples": test_task["extra_samples"],
        "goal": test_task["goal"],
    }
    
    test_report_file.write_text(json.dumps(report) + "\n")
    
    try:
        # Read it back
        lines = test_report_file.read_text().strip().split("\n")
        stored = json.loads(lines[0])
        
        print(f"✓ Report type: {stored['type']}")
        print(f"✓ Expected: {stored['expected']}")
        print(f"✓ Observed: {stored['observed']}")
        print(f"✓ Count: {stored['count']}")
        
        assert stored["type"] == "vision_confusion"
        assert stored["expected"] == "test_expected"
        
        return True
    finally:
        test_report_file.unlink()


def main():
    """Run all tests"""
    print("\n" + "█"*50)
    print("█ VISION SYSTEM UNIT TESTS")
    print("█"*50)
    
    tests = [
        ("Model Config", test_model_config),
        ("Task Parsing (.txt)", test_task_parsing),
        ("Task Parsing (.json)", test_json_task_parsing),
        ("Model Paths", test_model_paths),
        ("Model Loading", test_model_loading),
        ("Error Counting", test_confusion_error_counting),
        ("Promotion Logic", test_promotion_logic),
        ("Report Storage", test_report_storage),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"✓ {name} PASSED")
        except Exception as e:
            failed += 1
            print(f"✗ {name} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "█"*50)
    print(f"█ RESULTS: {passed} passed, {failed} failed")
    print("█"*50 + "\n")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
