#!/usr/bin/env python3

import json
import sys
import shutil
import argparse
from pathlib import Path

from read_word_lib import read_word


def ensure_model_exists(model_path):
    """
    Ensure model exists. If not, try to initialize
    from existing weights.
    
    Raises error if model cannot be created.
    """
    model_path = Path(model_path)
    
    if model_path.exists():
        return True
    
    # Try to copy from original weights
    original_weights = (
        Path("organs/eyes/models/digital_text")
        / "weights.pt"
    )
    
    if original_weights.exists():
        print(
            f"Initializing {model_path.name} "
            f"from weights.pt..."
        )
        shutil.copy(
            original_weights,
            model_path
        )
        return True
    
    raise FileNotFoundError(
        f"Model not found: {model_path}\n"
        f"Original weights also missing: "
        f"{original_weights}\n"
        "Run training first."
    )


def benchmark_model(model_path=None):
    """
    Benchmark a specific model.
    
    If model_path is None, uses current active
    model from organs/eyes/models/digital_text/weights.pt
    
    Returns dict with metrics:
    {
        "letter_accuracy": float (0-100),
        "word_accuracy": float (0-100),
        "words_correct": int,
        "total_words": int,
    }
    """
    TESTS = [
        "print",
        "hello",
        "world",
        "class",
        "return",
        "import",
    ]

    total_correct = 0
    total_letters = 0
    correct_words = 0

    for word in TESTS:
        image = f"benchmarks/{word}.png"
        observed = read_word(
            image,
            debug=False,
            model_path=model_path
        )

        if observed == word:
            correct_words += 1

        for expected_char, observed_char in zip(
            word,
            observed
        ):
            if expected_char == observed_char:
                total_correct += 1
            total_letters += 1

    letter_accuracy = (
        100 * total_correct / total_letters
        if total_letters > 0
        else 0
    )
    word_accuracy = (
        100 * correct_words / len(TESTS)
        if TESTS
        else 0
    )

    return {
        "letter_accuracy": round(
            letter_accuracy,
            1
        ),
        "word_accuracy": round(
            word_accuracy,
            1
        ),
        "words_correct": correct_words,
        "total_words": len(TESTS),
    }


def compare_models(
    active_model_path=None,
    candidate_model_path=None,
    json_mode=False
):
    """
    Compare active vs candidate model.
    
    Args:
        active_model_path: Path to active model
        candidate_model_path: Path to candidate model
        json_mode: If True, suppress human-readable output
    
    Returns dict:
    {
        "active": {...metrics...},
        "candidate": {...metrics...},
        "winner": "active" or "candidate",
        "improvement": float (percentage points),
    }
    """
    if not json_mode:
        print()
        print("=" * 40)
        print("BENCHMARK: ACTIVE vs CANDIDATE")
        print("=" * 40)
        print()

    # Ensure models exist
    try:
        if active_model_path:
            ensure_model_exists(active_model_path)
        if candidate_model_path:
            ensure_model_exists(candidate_model_path)
    except FileNotFoundError as e:
        if json_mode:
            print(json.dumps({
                "error": str(e),
                "winner": None
            }), file=sys.stdout)
        else:
            print(f"ERROR: {e}", file=sys.stderr)
        return None

    # Benchmark active model
    if not json_mode:
        print("Benchmarking active model...")
    active_metrics = benchmark_model(
        active_model_path
    )
    if not json_mode:
        print(
            f"Active:    {active_metrics['letter_accuracy']:.1f}% "
            f"letter accuracy"
        )

    # Benchmark candidate model
    if not json_mode:
        print("Benchmarking candidate model...")
    candidate_metrics = benchmark_model(
        candidate_model_path
    )
    if not json_mode:
        print(
            f"Candidate: {candidate_metrics['letter_accuracy']:.1f}% "
            f"letter accuracy"
        )

    # Determine winner
    active_acc = active_metrics[
        "letter_accuracy"
    ]
    candidate_acc = candidate_metrics[
        "letter_accuracy"
    ]

    improvement = candidate_acc - active_acc

    if candidate_acc > active_acc:
        winner = "candidate"
        status = "✓ PROMOTE"
    elif candidate_acc == active_acc:
        winner = "tie"
        status = "← KEEP ACTIVE"
    else:
        winner = "active"
        status = "✗ REJECT"

    if not json_mode:
        print()
        print(f"{status}")
        print(
            f"Improvement: "
            f"{improvement:+.1f} percentage points"
        )
        print()

    return {
        "active": active_metrics,
        "candidate": candidate_metrics,
        "winner": winner,
        "improvement": improvement,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compare active vs candidate model"
    )
    parser.add_argument(
        "active",
        nargs="?",
        help="Path to active model"
    )
    parser.add_argument(
        "candidate",
        nargs="?",
        help="Path to candidate model"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON only (no human-readable)"
    )
    
    args = parser.parse_args()
    
    if not args.active:
        parser.print_help()
        sys.exit(1)

    result = compare_models(
        args.active,
        args.candidate,
        json_mode=args.json
    )
    
    if result is None:
        sys.exit(1)
    
    # Always output JSON
    print(json.dumps(result, indent=2))
