"""Compare two eval runs side by side: baseline vs the small-chunk experiment.

Run from the project root, AFTER you have created the second business
("EvalBiz") and uploaded + embedded the same roadmap PDF there with the
smaller chunk size:

    python -m evals.compare_runs <baseline_business_id> <evalbiz_business_id>

It runs evals/run_evals.py once per business, saves each run's full
output to evals/baseline.txt and evals/small_chunks.txt, and prints the
three scores side by side so you can see at a glance whether smaller
chunks helped, hurt, or changed nothing.
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCORES = ("Retrieval hit rate", "Answer pass rate", "Fallback pass rate")


def run_eval(business_id: str) -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "evals.run_evals", business_id],
        capture_output=True,
        text=True,
    )
    return proc.stdout + proc.stderr


def extract_scores(output: str) -> dict[str, str]:
    scores = {}
    for name in SCORES:
        match = re.search(rf"{re.escape(name)}\s*:\s*(\d+/\d+)", output)
        scores[name] = match.group(1) if match else "?"
    return scores


def main() -> None:
    if len(sys.argv) != 3:
        print("usage: python -m evals.compare_runs 5741e737-3e78-4b9b-bb75-6f2461004b79 e970b94b-2593-44e5-ab20-7f0665f093b2")
        sys.exit(2)

    baseline_id, experiment_id = sys.argv[1], sys.argv[2]

    baseline_out = run_eval(baseline_id)
    (HERE / "baseline.txt").write_text(baseline_out, encoding="utf-8")

    experiment_out = run_eval(experiment_id)
    (HERE / "small_chunks.txt").write_text(experiment_out, encoding="utf-8")

    base = extract_scores(baseline_out)
    exp = extract_scores(experiment_out)

    print(f"{'Score':<20} {'Baseline':<10} {'Small chunks':<12}")
    for name in SCORES:
        print(f"{name:<20} {base[name]:<10} {exp[name]:<12}")

    print()
    print("Full outputs saved to evals/baseline.txt and evals/small_chunks.txt")


if __name__ == "__main__":
    main()
