"""Run the offline Relay demo or collect a live OpenAI pilot."""

import argparse
from pathlib import Path

from .benchmark import compare, load_run, suggest

DEMO_PATH = Path(__file__).with_name("demo.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode")
    commands.add_parser("demo", help="score the bundled simulated run")
    live = commands.add_parser("live", help="make billable OpenAI API calls")
    live.add_argument("--dataset", type=Path, help="JSON questions or Relay run (default: bundled FinQA development set)")
    live.add_argument("--output", type=Path, required=True, help="new JSON run file")
    live.add_argument("--limit", type=int, choices=range(1, 351), default=5, help="pilot question limit (default 5)")
    args = parser.parse_args()

    try:
        if args.mode == "live":
            from .credentials import get_key
            from .live import collect
            key = get_key()
            if not key:
                parser.error("Set OPENAI_API_KEY locally or save it in macOS Keychain")
            return collect(args.dataset, args.output, args.limit, key)

        run = load_run(DEMO_PATH.read_bytes())
        summaries, _ = compare(run, run.questions)
        print("Simulated demo · fictional reports, scripted responses and illustrative usage")
        for summary in summaries.values():
            print(
                f"{summary.tier}: {summary.correct}/{summary.total} correct, "
                f"${summary.cost_per_1000:.3f} per 1,000 correct, "
                f"p50 {summary.median_ms:.0f} ms, p95 {summary.p95_ms:.0f} ms"
            )
        print("Illustrative decision:", suggest(summaries, 0.90, 0.05)[0])
        return 0
    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Relay could not run: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
