# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""`phosphor-calculator` and `python -m phosphor_calculator`."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--version" in argv or "-V" in argv:
        from . import __version__
        print(f"Phosphor Calculator {__version__}")
        return 0
    if "--help" in argv or "-h" in argv:
        print("Usage: phosphor-calculator [--version]\n\n"
              "A calculator. Type a sum and press Enter. Nothing leaves this computer.")
        return 0
    from .ui.app import run
    return run(sys.argv[:1] + argv)


if __name__ == "__main__":
    raise SystemExit(main())
