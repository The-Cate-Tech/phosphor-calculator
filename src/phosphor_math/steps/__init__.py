# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Worked solutions, step by step, with every step checked.

    solve("2x + 3 = 11")                      -> Solution
    solve("x^2 - 5x + 6 = 0", method="formula")
    solve("x^2 sin(x)", task="derivative")
    solve("x*e^x", task="integral")

No model is involved. The rules are written out here in code, SymPy does the algebra, and
every line is tested against the problem before it is shown (D26). If a check fails, or no
rule fits, the answer is given without steps and says so; nothing is ever made up.
"""

from __future__ import annotations

from .core import LEVEL_ANSWER, LEVEL_STEPS, METHODS, TASKS, Solution, Step, solve

__all__ = ["solve", "Solution", "Step", "TASKS", "METHODS", "LEVEL_STEPS", "LEVEL_ANSWER"]
