from pathlib import Path
import json
import time

from read_word_lib import read_word

TESTS = [
    "print",
    "hello",
    "world",
    "class",
    "return",
    "import",
]

ERRORS_FILE = Path(
    "state/vision_errors.jsonl"
)

ERRORS_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

errors_log = open(
    ERRORS_FILE,
    "a"
)


def letter_accuracy(
    expected,
    observed
):
    correct = 0
    for a, b in zip(
        expected,
        observed
    ):
        if a == b:
            correct += 1
    return (
        correct,
        len(expected)
    )


total_correct = 0
total_letters = 0
correct_words = 0

print()
print("=" * 32)
print("VISION BENCHMARK")
print("=" * 32)
print()

for word in TESTS:
    image = (
        f"benchmarks/{word}.png"
    )
    observed = read_word(
        image,
        debug=False
    )
    print(
        f"{word:8} -> {observed}"
    )
    if observed == word:
        correct_words += 1
    correct, total = (
        letter_accuracy(
            word,
            observed
        )
    )
    total_correct += correct
    total_letters += total
    
    # Track character-level errors
    for expected_char, observed_char in zip(
        word,
        observed
    ):
        if expected_char != observed_char:
            error = {
                "expected": expected_char,
                "observed": observed_char,
            }
            errors_log.write(
                json.dumps(error)
                + "\n"
            )

print()
print(
    f"Letter Accuracy: "
    f"{100 * total_correct / total_letters:.1f}%"
)
print(
    f"Word Accuracy: "
    f"{100 * correct_words / len(TESTS):.1f}%"
)

# Record results to vision_reports
report = {
    "ts": int(time.time()),
    "letter_accuracy": round(
        100 * total_correct / total_letters,
        1
    ),
    "word_accuracy": round(
        100 * correct_words / len(TESTS),
        1
    ),
}

reports_file = Path(
    "state/vision_reports.jsonl"
)
reports_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(reports_file, "a") as rf:
    rf.write(json.dumps(report) + "\n")

errors_log.close()
