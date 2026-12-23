# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Scientific arithmetic: everything basic mode does, plus powers, roots, trig and logs.

Two kinds of number (D24):

- EXACT, a fraction, for as long as an exact answer exists: 2^10, √16, sin 30°, log 1000.
- CLOSE, worked to 50 digits by mpmath and shown to 16, when none does: √2, sin 1, π.
  `Result.exact` says which one an answer is, and the display says so too.

The parser is basic mode's own (same signs, same percent, same thousands commas) with more
things allowed where a number can stand. Still no `eval()`: a name that is not in the lists
below is an error.

    power    :=  postfix ( "^" signed )?        2^3^2 = 2^(3^2),  -3^2 = -(3^2),  2^-1 = 0.5
    postfix  :=  atom ( "!" | "²" | "³" )*
    atom     :=  number | "(" sum ")" | "|" sum "|" | π | e | ans | function "(" sum ")" | √ atom
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import factorial, isqrt

from .basic import (
    _ADD, _DIGITS, _DIV, _MUL, _SUB, MAX_DEPTH, MAX_DIGITS, MAX_LENGTH, CalcError, _Parser,
)

__all__ = ["Result", "evaluate_scientific", "FUNCTIONS", "DIGITS"]

DIGITS = 50                       # worked to this many; 16 are shown
_WORK = 65                        # guard digits on top, so the 50 are right
_TINY = Fraction(1, 10 ** 45)     # below this, next to the numbers it came from, it is rounding dust
MAX_FACTORIAL = 1000

FUNCTIONS = ("asin", "acos", "atan", "sin", "cos", "tan", "ln", "log2", "log", "exp", "sqrt", "cbrt", "abs")
_ALIASES = {"sin\u207b\u00b9": "asin", "cos\u207b\u00b9": "acos", "tan\u207b\u00b9": "atan"}
# The number e has its own letter, ℯ, because "2e+3" already means 2000. The e key and a typed e
# that doesn't follow a digit both give ℯ (D25).
_CONSTANTS = ("\u03c0", "pi", "ans", "\u212f", "e")


@dataclass(frozen=True)
class Result:
    value: Fraction
    exact: bool = True


class _Close(Fraction):
    """A 50-digit value that stands for a number with no exact form. The parser turns every
    result that touches one into another one, so closeness is never lost on the way."""
    __slots__ = ()


def evaluate_scientific(text: str, exact: dict[str, Fraction] | None = None, degrees: bool = True,
                        ans: Fraction | None = None, close: set[str] | None = None) -> Result:
    """Work out `text`. `exact` is as in basic.evaluate; `close` names the keys in it whose value
    is a 50-digit one, not an exact one; `ans` is what "ans" means."""
    if not isinstance(text, str):
        raise CalcError("Nothing to work out.")
    if len(text) > MAX_LENGTH:
        raise CalcError(f"Too long (more than {MAX_LENGTH} characters).")
    values = {k: (_Close(v) if close and k in close else v) for k, v in (exact or {}).items()}
    value = _Sci(text, values, degrees, ans).run()
    return Result(Fraction(value), not isinstance(value, _Close))


# ------------------------------------------------------------------ numbers
def _mp():
    import mpmath                 # loaded on first need: basic mode never pays for it

    return mpmath


def _close(fn, *args) -> Fraction:
    """fn(*args) worked to 50 digits. The arguments are fractions, the answer is a _Close."""
    mpmath = _mp()
    with mpmath.workdps(_WORK):
        try:
            r = fn(mpmath, *[mpmath.mpf(a.numerator) / a.denominator for a in args])
        except (OverflowError, MemoryError):
            raise CalcError("That number is too large to work with.") from None
        except ZeroDivisionError:
            raise CalcError("Cannot divide by zero.") from None
        if isinstance(r, mpmath.mpc) or mpmath.isnan(r) or mpmath.isinf(r):
            raise CalcError("That has no real answer.")
        sign, man, exp, _bc = r._mpf_
        if abs(exp) > MAX_DIGITS * 4:
            raise CalcError("That number is too large to work with.")
        value = Fraction(int(man)) * Fraction(2) ** int(exp)
        return _Close(-value if sign else value)


def _root(value: Fraction, n: int) -> Fraction | None:
    """The exact n-th root of a positive fraction, or None if it isn't a fraction."""
    def whole(k: int) -> int | None:
        if n == 2:
            r = isqrt(k)
        else:
            r = 1 << -(-k.bit_length() // n)       # Newton's method on whole numbers, from above
            while True:
                nxt = ((n - 1) * r + k // r ** (n - 1)) // n
                if nxt >= r:
                    break
                r = nxt
        return r if r ** n == k else None

    if value == 0:
        return Fraction(0)
    p, q = whole(value.numerator), whole(value.denominator)
    return None if p is None or q is None else Fraction(p, q)


def _bits(value: Fraction) -> int:
    return max(value.numerator.bit_length(), value.denominator.bit_length())


def power(base: Fraction, exp: Fraction, at: int | None = None) -> Fraction:
    close = isinstance(base, _Close) or isinstance(exp, _Close)
    if exp.denominator == 1 and not isinstance(exp, _Close):
        n = exp.numerator
        if base == 0 and n <= 0:
            raise CalcError("0 to the power 0 has no agreed value." if n == 0 else "Cannot divide by zero.", at)
        if base in (1, -1) and not close:
            return Fraction(base) if n % 2 else Fraction(1)
        if not close:
            if (_bits(base) - 1) * abs(n) <= MAX_DIGITS * 3 or base.denominator == 1 and (_bits(base) - 1) * abs(n) <= MAX_DIGITS * 4:
                return Fraction(base) ** n
            size = _bits(abs(base)) if base.denominator == 1 else 0
            if size or abs(n) > 10 ** 12:          # a whole number that long, or not worth trying
                raise CalcError("That number is too large to work with.", at)
            # 1.000137^3650 (daily interest) has an exact answer 40,000 digits long: 50 will do
            r = _close(lambda m, b, e: m.power(b, e), abs(base), exp)
            return _Close(-r) if base < 0 and n % 2 else r
        if _bits(base) * abs(n) <= 4000:
            return _Close(Fraction(base) ** n)
        if base < 0:
            r = power(_Close(-base), exp, at)
            return _Close(-r) if n % 2 else r
    if base == 0:
        if exp > 0:
            return Fraction(0)
        raise CalcError("Cannot divide by zero.", at)
    if base < 0 and exp.denominator != 1:
        if exp.denominator % 2 == 0 or close:
            raise CalcError("A root like that of a negative number is not a real number.", at)
        r = power(-base, exp, at)                  # (-8)^(1/3) = -2
        return -r if exp.numerator % 2 and not isinstance(r, _Close) else (
            _Close(-r) if exp.numerator % 2 else r)
    if not close and 1 < exp.denominator <= 1000:
        root = _root(base, exp.denominator)
        if root is not None:
            return power(root, Fraction(exp.numerator), at)
    return _close(lambda m, b, e: m.power(b, e), base, exp)


# angles whose sine is a fraction, in twelfths of half a turn (15 degrees)
_SIN = {0: Fraction(0), 2: Fraction(1, 2), 6: Fraction(1), 10: Fraction(1, 2), 12: Fraction(0),
        14: Fraction(-1, 2), 18: Fraction(-1), 22: Fraction(-1, 2)}


def _trig(name: str, x: Fraction, degrees: bool, at: int) -> Fraction:
    if degrees and not isinstance(x, _Close):
        twelfths = (x % 360) / 15
        if twelfths.denominator == 1:
            k = twelfths.numerator
            if name == "tan":
                if k % 12 == 6:
                    raise CalcError("tan has no value there (90\u00b0, 270\u00b0, \u2026).", at)
                exact = {0: 0, 3: 1, 9: -1}.get(k % 12)
                if exact is not None:
                    return Fraction(exact)
            else:
                exact = _SIN.get(k if name == "sin" else (k + 6) % 24)
                if exact is not None:
                    return exact
    if not degrees and x == 0:
        return Fraction(1 if name == "cos" else 0)
    if abs(x) > 10 ** 30:
        raise CalcError("That angle is too large to be meaningful.", at)

    def angle(m, v):
        return v * m.pi / 180 if degrees else v
    if name == "tan":
        c = _close(lambda m, v: m.cos(angle(m, v)), x)
        if abs(c) < _TINY:
            raise CalcError("tan has no value there.", at)
    r = _close(lambda m, v: getattr(m, name)(angle(m, v)), x)
    return _Close(0) if abs(r) < _TINY else r


def _arc(name: str, x: Fraction, degrees: bool, at: int) -> Fraction:
    if name in ("asin", "acos") and abs(x) > 1:
        raise CalcError(f"{name[1:]} never goes above 1 or below \u22121, so there is no such angle.", at)
    if degrees and not isinstance(x, _Close):
        table = {"asin": {0: 0, Fraction(1, 2): 30, 1: 90, Fraction(-1, 2): -30, -1: -90},
                 "acos": {1: 0, Fraction(1, 2): 60, 0: 90, Fraction(-1, 2): 120, -1: 180},
                 "atan": {0: 0, 1: 45, -1: -45}}[name]
        if x in table:
            return Fraction(table[x])
    if x == (1 if name == "acos" else 0):
        return Fraction(0)
    return _close(lambda m, v: getattr(m, name)(v) * (180 / m.pi if degrees else 1), x)


def _log(name: str, x: Fraction, at: int) -> Fraction:
    if x <= 0:
        raise CalcError("Logs only exist for numbers above zero.", at)
    if x == 1:
        return Fraction(0)
    base = {"log": 10, "log2": 2}.get(name)
    if base and not isinstance(x, _Close):
        n, up = (x.numerator, 1) if x.denominator == 1 else (x.denominator, -1) if x.numerator == 1 else (0, 0)
        k = 0
        while n and n % base == 0:
            n //= base
            k += 1
        if n == 1:
            return Fraction(k * up)
    return _close(lambda m, v: m.log(v) if base is None else m.log(v) / m.log(base), x)


def apply(name: str, x: Fraction, degrees: bool, at: int) -> Fraction:
    if name in ("sin", "cos", "tan"):
        return _trig(name, x, degrees, at)
    if name in ("asin", "acos", "atan"):
        return _arc(name, x, degrees, at)
    if name in ("ln", "log", "log2"):
        return _log(name, x, at)
    if name == "exp":
        return power_e(x, at)
    if name == "abs":
        return -x if x < 0 and not isinstance(x, _Close) else _Close(abs(x)) if isinstance(x, _Close) else x
    if name == "sqrt":
        if x < 0:
            raise CalcError("A negative number has no real square root.", at)
        return power(x, Fraction(1, 2), at)
    if name == "cbrt":
        if x < 0:
            r = power(Fraction(-x) if not isinstance(x, _Close) else _Close(-x), Fraction(1, 3), at)
            return _Close(-r) if isinstance(r, _Close) else -r
        return power(x, Fraction(1, 3), at)
    raise CalcError("That function is not known.", at)     # not reachable: names come from FUNCTIONS


def power_e(x: Fraction, at: int) -> Fraction:
    if x == 0:
        return Fraction(1)
    if abs(x) > MAX_DIGITS * 2:
        raise CalcError("That number is too large to work with.", at)
    return _close(lambda m, v: m.exp(v), x)


# ------------------------------------------------------------------ the parser
class _Sci(_Parser):
    _LONE_E = "An e after a digit is a power of ten (2e3 = 2000). For the number \u212f, use its key."

    def __init__(self, text, exact, degrees, ans):
        super().__init__(text, exact)
        self.degrees = degrees
        self.ans = ans
        self.bars = 0

    # Fraction's own arithmetic gives plain fractions back, so these three put the flag on again.
    def _tag(self, value: Fraction, a: Fraction, b: Fraction, dust: bool = False) -> Fraction:
        if not (isinstance(a, _Close) or isinstance(b, _Close)):
            return value
        if dust and value != 0 and abs(value) < _TINY * max(abs(a), abs(b)):
            return _Close(0)                       # √2 × √2 − 2 is 0, not 3e−51
        if _bits(value) > 1000:                    # keep 50 digits, not a fraction that grows for ever
            value = _close(lambda m, v: v, value)
        return _Close(value)

    def _sum(self):
        value, is_pct = self._product()
        while True:
            ch = self._peek()
            if not ch or (ch not in _ADD and ch not in _SUB):
                return value, is_pct
            if is_pct:
                value, is_pct = self._tag(value / 100, value, value), False
            at = self.i
            self.i += 1
            right, right_pct = self._product()
            if right_pct:
                right = self._tag(value * right / 100, value, right)
            value = self._tag(value + right if ch in _ADD else value - right, value, right, dust=True)
            self._check(value, at)

    def _starts_value(self, ch: str) -> bool:
        """True where a multiplication sign may be left out: 2π, 3(4), 2√5, (1+2)sin(30)."""
        return bool(ch) and (ch in "(\u221a\u221b" or ch == "|" and not self.bars or self._name() != "")

    def _product(self):
        value, is_pct = self._signed()
        while True:
            ch = self._peek()
            if is_pct and ch and (ch in _MUL or ch in _DIV or self._starts_value(ch)):
                value, is_pct = self._tag(value / 100, value, value), False
            at = self.i
            if ch and ch in _MUL:
                self.i += 1
                right, right_pct = self._signed()
            elif ch and ch in _DIV:
                self.i += 1
                right, right_pct = self._signed()
                if right == 0:
                    raise CalcError("Cannot divide by zero.", at)
            elif self._starts_value(ch):
                right, right_pct = self._percent()
            else:
                return value, is_pct
            if right_pct:
                right = self._tag(right / 100, right, right)
            value = self._tag(value / right if ch in _DIV else value * right, value, right)
            self._check(value, at)

    def _signed(self):
        negative = False
        while (ch := self._peek()) and (ch in _SUB or ch in _ADD):
            negative ^= ch in _SUB
            self.i += 1
        value, is_pct = self._percent()
        return (self._tag(-value, value, value) if negative else value), is_pct

    def _deeper(self) -> None:
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise CalcError("Too many brackets inside brackets.", self.i)

    def _percent(self):
        value, is_pct = self._power()
        while self._peek() == "%":
            self.i += 1
            if is_pct:
                value = self._tag(value / 100, value, value)
            is_pct = True
        return value, is_pct

    def _power(self):
        value, is_pct = self._postfix()
        # "10%^2": the percent belongs to the 10
        if self._peek() == "%" and self.s[self.i + 1:].lstrip()[:1] == "^":
            self.i += 1
            value, is_pct = self._tag(value / 100, value, value), False
        if self._peek() == "^":
            at = self.i
            self.i += 1
            if is_pct:
                value, is_pct = self._tag(value / 100, value, value), False
            self._deeper()
            exp = self._exponent()
            self.depth -= 1
            value = self._check(power(value, exp, at), at)
        return value, is_pct

    def _exponent(self) -> Fraction:
        ch = self._peek()
        if ch and (ch in _SUB or ch in _ADD):
            self.i += 1
            self._deeper()
            v = self._exponent()
            self.depth -= 1
            return self._tag(-v, v, v) if ch in _SUB else v
        v, is_pct = self._power()
        return self._tag(v / 100, v, v) if is_pct else v

    def _postfix(self):
        value, is_pct = self._atom()
        while True:
            ch = self._peek()
            if ch and ch in "!\u00b2\u00b3" and is_pct:
                value, is_pct = self._tag(value / 100, value, value), False
            if ch == "!":
                if isinstance(value, _Close) or value.denominator != 1 or value < 0:
                    raise CalcError("Factorials (!) only work on whole numbers from 0 up.", self.i)
                if value > MAX_FACTORIAL:
                    raise CalcError(f"Factorials go up to {MAX_FACTORIAL}!.", self.i)
                value = Fraction(factorial(int(value)))
            elif ch and ch in "\u00b2\u00b3":
                value = self._check(power(value, Fraction(2 if ch == "\u00b2" else 3), self.i), self.i)
            else:
                return value, is_pct
            self.i += 1

    def _name(self) -> str:
        """The function or constant starting here, or ""."""
        rest = self.s[self.i:self.i + 8]
        low = rest.lower()
        for shown, name in _ALIASES.items():
            if low.startswith(shown):
                return name
        for name in FUNCTIONS + _CONSTANTS:
            if low.startswith(name):
                return name
        return ""

    def _atom(self):
        ch = self._peek()
        at = self.i
        if ch in ("\u221a", "\u221b"):
            self.i += 1
            self._deeper()
            value, is_pct = self._postfix()
            self.depth -= 1
            if is_pct:
                value = self._tag(value / 100, value, value)
            return self._check(apply("sqrt" if ch == "\u221a" else "cbrt", value, self.degrees, at), at), False
        if ch == "|":
            self._deeper()
            self.i += 1
            self.bars += 1
            value, is_pct = self._sum()
            if self._peek() != "|":
                raise CalcError("A | is missing its partner.", at)
            self.i += 1
            self.bars -= 1
            self.depth -= 1
            return apply("abs", self._tag(value / 100, value, value) if is_pct else value, True, at), False
        name = self._name()
        if not name:
            if ch and ch.isalpha():
                raise CalcError(f"\u201c{ch}\u201d is not a function or number P-Calc knows.", at)
            bars, self.bars = self.bars, 0 if ch == "(" else self.bars
            r = super()._atom()
            self.bars = bars
            return r
        shown = next((k for k, v in _ALIASES.items() if v == name and self.s[at:].lower().startswith(k)), name)
        self.i += len(shown)
        if name in ("\u03c0", "pi"):
            return _close(lambda m: m.pi + 0), False
        if name in ("e", "\u212f"):
            return _close(lambda m: m.e + 0), False
        if name == "ans":
            if self.ans is None:
                raise CalcError("There is no last answer yet.", at)
            return self.ans, False
        if self._peek() != "(":
            raise CalcError(f"Put brackets after {shown}, like {shown}(30).", self.i)
        bars, self.bars = self.bars, 0
        value, is_pct = super()._atom()
        self.bars = bars
        if is_pct:
            value = self._tag(value / 100, value, value)
        return self._check(apply(name, value, self.degrees, at), at), False

    def _check(self, value, pos):
        super()._check(value, pos)
        return value

    def _unexpected(self, ch: str) -> str:
        if ch in _DIGITS:
            return "A sign is missing before this number."
        if ch == "|":
            return "A | is missing its partner."
        return super()._unexpected(ch)
