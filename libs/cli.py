"""Small CLI for operators: inspect config, run the eval gate, smoke a NIM."""
from __future__ import annotations

import argparse
import json
import sys

from libs.config import get_settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="northstar")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("config", help="Print resolved configuration")
    sub.add_parser("eval-gate", help="Run the eval-as-gate check")

    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    if args.cmd == "config":
        s = get_settings()
        print(json.dumps({k: str(v) for k, v in s.model_dump().items()}, indent=2))
        return 0
    if args.cmd == "eval-gate":
        from eval.run_gate import run

        return 0 if run() else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
