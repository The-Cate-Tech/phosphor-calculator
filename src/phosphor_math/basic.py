# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Everyday arithmetic, done exactly.

Every number is a `fractions.Fraction` (a whole number over a whole number), so nothing is
ever rounded while it is being worked out: 0.1 + 0.2 is 3/10, and 1 / 3 * 3 is 1. Binary
floating point is never used. Rounding happens once, in `formatting.py`, and only when a
result has no end (1 / 3) and has to fit on a display.

The text is read by the small parser below. Python's `eval()` is never used, so nothing
typed, pasted or (later) read from a file by a model can run code (D3).

Grammar, lowest priority first:

    sum      :=  product ( ("+" | "-") product )*
    product  :=  signed ( ("*" | "/") signed  |  "(" ... )*      2(3 + 4) means 2 * (3 + 4)
    signed   :=  ("-" | "+") signed  |  percent
    percent  :=  atom "%"*
    atom     :=  number  |  "(" sum ")"
    number   :=  digits, with an optional point, thousands commas (1,000) and power of ten (1.5e+21)

Percent works the way a phone or pocket calculator does (D6):

    100 + 10%   = 110      after + or -, "10%" means 10 percent OF WHAT IS ON THE LEFT
    100 - 10%   = 90
    200 * 10%   = 20       after * or /, and on its own, "10%" means 10 / 100
    50%         = 0.5
    100 + 10% * 2 = 100.2  a percent that is multiplied first is plain 10 / 100 (iOS: 100.2)
    100 + 10% + 10% = 121  each percent is of the running total, like the key (iOS: 121)
    100 + (10%) = 110      a bracket around a pure percent keeps the flag
    10%%        = 0.001
"""

from __future__ import annotations

from fractions import Fraction

__all__ = ["CalcError", "evaluate", "MAX_DIGITS", "MAX_LENGTH", "MAX_DEPTH", "MAX_EXPONENT"]

# Limits that keep a pasted monster from freezing the window. Far beyond everyday use.
MAX_LENGTH = 2000   # characters in one expression
MAX_DIGITS = 4000   # digits in any number on the way to the answer (Python itself refuses
                    # to print a whole number of more than 4300, D23)
MAX_DEPTH = 100     # brackets inside brackets
MAX_EXPONENT = MAX_DIGITS - 1  # magnitude of a power of ten
_MAX_BITS = MAX_DIGITS * 3322 // 1000

_ADD = "+"
_SUB = "-\u2212"                # hyphen-minus and the real minus sign
_MUL = "*\u00d7\u00b7\u22c5xX"  # * × · ⋅ and the letter x (basic mode has no unknowns)
_DIV = "/\u00f7"                # / ÷
_DIGITS = "0123456789"
_SPACES = " \t\u00a0\u2009\u202f"


class CalcError(ValueError):
    """Something in the expression cannot be worked out. `pos` is where, counted from 0."""

    def __init__(self, message: str, pos: int | None = None):
        super().__init__(message)
        self.message = message
        self.pos = pos


def evaluate(text: str, exact: dict[str, Fraction] | None = None) -> Fraction:
    """Work out `text` exactly. Raises CalcError with a plain-words reason if it can't.

    `exact` maps a number as it was SHOWN to the exact value behind it. A display can only
    show 1/3 as 0.3333333333333333; when that text comes back in (the last answer, a line
    reused from the history), the caller passes {"0.3333333333333333": Fraction(1, 3)} and
    the sum carries on from the exact value, so 1 / 3 = , then * 3 = , gives 1 (D7).
    """
    if not isinstance(text, str):
        raise CalcError("Nothing to work out.")
    if len(text) > MAX_LENGTH:
        raise CalcError(f"Too long (more than {MAX_LENGTH} characters).")
    return _Parser(text, exact or {}).run()


class _Parser:
    """Percent is carried as a flag: a value marked as a percent is still "10", not 0.1, until
    the operator next to it decides what it means (D6)."""

    _LONE_E = "A power of ten needs digits after the e (1.5e+21)."

    def __init__(self, text: str, exact: dict[str, Fraction]):
        self.exact = exact
        self.s = text
        self.i = 0
        self.depth = 0

    # ------------------------------------------------------------ helpers
    def _skip(self) -> None:
        while self.i < len(self.s) and self.s[self.i] in _SPACES:
            self.i += 1

    def _peek(self) -> str:
        self._skip()
        return self.s[self.i] if self.i < len(self.s) else ""

    @staticmethod
    def _check(value: Fraction, pos: int) -> Fraction:
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > _MAX_BITS:
            raise CalcError("That number is too large to work with.", pos)
        return value

    # ------------------------------------------------------------ grammar
    def run(self) -> Fraction:
        if not self._peek():
            raise CalcError("Nothing to work out.", 0)
        value, is_pct = self._sum()
        ch = self._peek()
        if ch == ")":
            raise CalcError("There is a ) with no ( before it.", self.i)
        if ch:
            raise CalcError(self._unexpected(ch), self.i)
        return value / 100 if is_pct else value

    def _unexpected(self, ch: str) -> str:
        if ch == ",":
            return "Commas only work as thousands separators (1,000). Use a point for decimals."
        if ch == "=":
            return "Leave out the = sign."
        if ch.isalpha():
            return f"\u201c{ch}\u201d is not something basic mode understands."
        return f"\u201c{ch}\u201d does not belong here."

    def _sum(self) -> tuple[Fraction, bool]:
        value, is_pct = self._product()
        while True:
            ch = self._peek()
            if not ch or (ch not in _ADD and ch not in _SUB):
                return value, is_pct
            if is_pct:                          # 10% + 100: a leading percent is plain 0.1
                value, is_pct = value / 100, False
            at = self.i
            self.i += 1
            right, right_pct = self._product()
            if right_pct:                       # 100 + 10%  ->  10 percent of the 100
                right = value * right / 100
            value = value + right if ch in _ADD else value - right
            self._check(value, at)
            is_pct = False

    def _product(self) -> tuple[Fraction, bool]:
        value, is_pct = self._signed()
        while True:
            ch = self._peek()
            if is_pct and ch and (ch in _MUL or ch in _DIV or ch == "("):
                value, is_pct = value / 100, False   # 10% * 2: multiplied first, so plain 0.1
            if ch and ch in _MUL:
                at = self.i
                self.i += 1
                right, right_pct = self._signed()
                if right_pct:
                    right = right / 100
                value = value * right
            elif ch and ch in _DIV:
                at = self.i
                self.i += 1
                right, right_pct = self._signed()
                if right_pct:
                    right = right / 100
                if right == 0:
                    raise CalcError("Cannot divide by zero.", at)
                value = value / right
            elif ch == "(":                     # 2(3 + 4): multiplication left unwritten
                at = self.i
                right, right_pct = self._percent()
                if right_pct:
                    right = right / 100
                value = value * right
            else:
                return value, is_pct
            self._check(value, at)
            is_pct = False

    def _signed(self) -> tuple[Fraction, bool]:
        negative = False
        while (ch := self._peek()) and (ch in _SUB or ch in _ADD):    # a loop: 2000 minus signs are fine
            negative ^= ch in _SUB
            self.i += 1
        value, is_pct = self._percent()
        return (-value if negative else value), is_pct

    def _percent(self) -> tuple[Fraction, bool]:
        value, is_pct = self._atom()
        while self._peek() == "%":
            self.i += 1
            if is_pct:                          # 10%%: the earlier percent becomes a plain number
                value = value / 100
            is_pct = True
        return value, is_pct

    def _atom(self) -> tuple[Fraction, bool]:
        ch = self._peek()
        at = self.i
        if ch == "(":
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise CalcError("Too many brackets inside brackets.", at)
            self.i += 1
            if self._peek() == ")":
                raise CalcError("These brackets are empty.", at)
            value, is_pct = self._sum()
            if self._peek() != ")":
                raise CalcError("A ( is missing its closing ).", at)
            self.i += 1
            self.depth -= 1
            return value, is_pct              # a bracket around a pure percent keeps the flag (D6)
        if ch and (ch in _DIGITS or ch == "."):
            return self._number(), False
        if not ch:
            raise CalcError("The expression stops too early.", at)
        if ch == ")":
            raise CalcError("There is a ) with no ( before it.", at)
        if ch in _MUL or ch in _DIV or ch == "%":
            raise CalcError(f"A number is missing before \u201c{ch}\u201d.", at)
        if ch == ",":
            raise CalcError(
                "Commas only work as thousands separators (1,000). Use a point for decimals.", at)
        if ch == "=":
            raise CalcError("Leave out the = sign.", at)
        if ch.isalpha():
            raise CalcError(f"\u201c{ch}\u201d is not something basic mode understands.", at)
        raise CalcError(f"\u201c{ch}\u201d does not belong here.", at)

    def _number(self) -> Fraction:
        s, start = self.s, self.i
        whole = ""
        groups_ok = True
        saw_comma = False
        run = 0
        first_group = True
        while self.i < len(s) and (s[self.i] in _DIGITS or s[self.i] == ","):
            c = s[self.i]
            if c == ",":
                # a comma must sit between digit groups: 1 to 3 digits first, then threes
                nxt = s[self.i + 1] if self.i + 1 < len(s) else ""
                if nxt not in _DIGITS or not nxt:
                    break
                if (first_group and not 1 <= run <= 3) or (not first_group and run != 3):
                    groups_ok = False
                saw_comma, first_group, run = True, False, 0
            else:
                whole += c
                run += 1
            self.i += 1
        if saw_comma and (run != 3 or not groups_ok):
            raise CalcError(
                "Commas only work as thousands separators (1,000). Use a point for decimals.", start)
        frac = ""
        if self.i < len(s) and s[self.i] == ".":
            self.i += 1
            while self.i < len(s) and s[self.i] in _DIGITS:
                frac += s[self.i]
                self.i += 1
            if self.i < len(s) and s[self.i] == ".":
                raise CalcError("A number can only have one decimal point.", self.i)
        if not whole and not frac:
            raise CalcError("A decimal point needs a digit beside it.", start)
        if len(whole) + len(frac) > MAX_DIGITS:
            raise CalcError("That number is too large to work with.", start)
        value = Fraction(int(whole or "0") * 10 ** len(frac) + int(frac or "0"), 10 ** len(frac))
        # a power of ten, as the display writes very large and very small results: 1.5e+21
        if self.i < len(s) and s[self.i] in "eE":
            j = self.i + 1
            neg = False
            if j < len(s) and (s[j] in _ADD or s[j] in _SUB):
                neg = s[j] in _SUB
                j += 1
            k = j
            while k < len(s) and s[k] in _DIGITS:
                k += 1
            if k == j:
                raise CalcError(self._LONE_E, self.i)
            power = int(s[j:k])
            if power > MAX_EXPONENT:
                raise CalcError("That number is too large to work with.", start)
            value = value / Fraction(10) ** power if neg else value * Fraction(10) ** power
            self.i = k
        if self.exact:
            shown = s[start:self.i].replace(",", "").replace("E", "e").replace("\u2212", "-")
            value = self.exact.get(shown, value)
        return self._check(value, start)
