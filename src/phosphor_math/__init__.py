# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Phosphor's shared maths engine.

This package holds the maths and nothing else: no Qt, no files, no model, no network.
`evaluate` and the formatting need only the standard library. `evaluate_scientific` loads
mpmath the first time an answer has no exact form, and `steps` loads SymPy. It is kept
apart from the calculator's interface so Phosphor Doc Doc and the future spreadsheet can
import the same code instead of carrying a second copy (docs/DECISIONS.md, D4).

    >>> from phosphor_math import evaluate, format_number
    >>> format_number(evaluate("0.1 + 0.2"))
    '0.3'
"""

from __future__ import annotations

from .basic import CalcError, evaluate
from .scientific import Result, evaluate_scientific
from .formatting import as_fraction_text, format_number, plain_number, shown_exactly

__all__ = ["CalcError", "evaluate", "format_number", "plain_number", "as_fraction_text",
           "shown_exactly", "Result", "evaluate_scientific"]
__version__ = "0.2.0"
