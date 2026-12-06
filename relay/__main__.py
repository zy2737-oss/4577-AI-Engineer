"""Collect a live OpenAI evaluation."""

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    live = commands.add_parser("live", help="make billable OpenAI API calls")
    live.add_argument("--dataset", type=Path, help="JSON questions or Relay run (default: bundled FinQA development set)")
    live.add_argument("--output", type=Path, required=True, help="new JSON run file")
    live.add_argument("--limit", type=int, choices=range(1, 351), default=5, help="pilot question limit (default 5)")
    args = parser.parse_args()

    try:
        from .credentials import get_key
        from .live import collect
        key = get_key()
        if not key:
            parser.error("Set OPENAI_API_KEY locally or save it in macOS Keychain")
        return collect(args.dataset, args.output, args.limit, key)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Relay could not run: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
