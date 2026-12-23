# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""`phosphor-calculator` and `python -m phosphor_calculator`."""

from __future__ import annotations

import sys

HELP = """Usage: phosphor-calculator [SUM]

With nothing after it, the calculator opens. With a sum, the answer is printed:

  phosphor-calculator "0.1 + 0.2"              0.3
  phosphor-calculator --steps "2x + 3 = 11"    the worked solution

  --steps PROBLEM   work it out step by step
  --radians         angles in radians (default: degrees)
  --selftest        check that this copy works, without opening a window on screen
  --tool-schema     what Phosphor can ask P-Calc to do, as JSON
  --cmd JSON        send one request to a running P-Calc whose Phosphor link is on
  --version         the version
  --help            this text

Nothing leaves this computer."""


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    from . import CREDIT, __version__

    if "--version" in argv or "-V" in argv:
        print(f"Phosphor Calculator {__version__}\n{CREDIT}")
        return 0
    if "--help" in argv or "-h" in argv:
        print(HELP)
        return 0
    if "--selftest" in argv:
        from .selftest import run_selftest

        return run_selftest()
    if "--tool-schema" in argv:
        import json

        from .link import TOOLS

        print(json.dumps(TOOLS, indent=2))
        return 0
    if argv and argv[0] == "--cmd":
        from .link import send

        try:
            print(send(" ".join(argv[1:])))
            return 0
        except OSError as err:
            print(err, file=sys.stderr)
            return 1
    degrees = "--radians" not in argv
    argv = [a for a in argv if a != "--radians"]
    if argv and argv[0] == "--steps" or argv and not argv[0].startswith("--"):
        return _terminal(argv, degrees)
    if argv:
        print(f"Unknown option {argv[0]}. Try --help.", file=sys.stderr)
        return 2
    from .ui.app import run

    return run(sys.argv[:1])


def _terminal(argv: list[str], degrees: bool) -> int:
    from phosphor_math import CalcError, evaluate_scientific, plain_number

    try:
        if argv[0] == "--steps":
            from . import solver

            print(solver.solve_and_wait(" ".join(argv[1:]), degrees=degrees).to_text())
        else:
            print(plain_number(evaluate_scientific(" ".join(argv), degrees=degrees).value))
        return 0
    except CalcError as err:
        print(err.message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
