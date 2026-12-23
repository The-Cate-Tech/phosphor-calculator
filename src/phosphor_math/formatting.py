# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Turning an exact result into something a display can show.

This is the only place a number is ever rounded (D5), and it is rounded for showing only:
the exact value stays in memory, in the history file and in whatever is calculated next.

- A result that ends (3/10, 1/8) is shown in full: 0.3, 0.125.
- A result that never ends (1/3) is shown to SIGNIFICANT digits, rounded half-even, and
  `as_fraction_text` gives the exact fraction to show beside it.
- Very large and very small results use powers of ten: 1.5e+21.
"""

from __future__ import annotations

from fractions import Fraction

__all__ = ["SIGNIFICANT", "format_number", "plain_number", "as_fraction_text", "is_exact_decimal",
           "shown_exactly"]

SIGNIFICANT = 16        # digits shown for a result that never ends
MAX_PLAIN_DIGITS = 21   # longer than this before the point, or more leading zeros after it: powers of ten
MINUS = "\u2212"


def is_exact_decimal(value: Fraction) -> bool:
    """True when the value has a decimal form that ends (its denominator is only 2s and 5s)."""
    d = value.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def _round_to(value: Fraction, digits: int) -> tuple[int, int]:
    """|value| as (mantissa, exponent): mantissa has `digits` digits, value ~ mantissa * 10**exponent."""
    v = abs(value)
    # exponent of the leading digit: a good guess from the sizes, then put right. Counting
    # digits with len(str(n)) would crash on very long numbers (D23).
    e = (v.numerator.bit_length() - v.denominator.bit_length()) * 30103 // 100000
    while v < Fraction(10) ** e:
        e -= 1
    while v >= Fraction(10) ** (e + 1):
        e += 1
    shift = digits - 1 - e
    scaled = v * Fraction(10) ** shift
    m = round(scaled)                 # Fraction.__round__ is round-half-even, exactly
    if len(str(m)) > digits:          # 9.99 rounded up to 10.0
        m //= 10
        shift -= 1
    return m, -shift


def _digits(value: Fraction) -> tuple[str, int, bool]:
    """(digit string without trailing zeros, exponent of the last digit, exact?) for |value|."""
    v = abs(value)
    if is_exact_decimal(v):
        d = v.denominator
        k = max(_count(d, 2), _count(d, 5))
        m = v.numerator * 10 ** k // d
        exp = -k
        while m.bit_length() > 256 and m % 10 ** 32 == 0:
            m //= 10 ** 32
            exp += 32
        digits = str(m) if m.bit_length() <= 512 else ""
        if digits and len(digits.rstrip("0") or "0") <= 60:
            stripped = digits.rstrip("0") or "0"
            exp += len(digits) - len(stripped)
            return stripped, exp, True
    m, exp = _round_to(v, SIGNIFICANT)
    digits = str(m)
    stripped = digits.rstrip("0") or "0"
    exp += len(digits) - len(stripped)
    return stripped, exp, False


def _count(n: int, p: int) -> int:
    c = 0
    while n % p == 0:
        n //= p
        c += 1
    return c


def _group(whole: str) -> str:
    out = []
    while len(whole) > 3:
        out.append(whole[-3:])
        whole = whole[:-3]
    out.append(whole)
    return ",".join(reversed(out))


def _render(value: Fraction, group: bool, minus: str) -> str:
    if value == 0:
        return "0"
    digits, exp, _ = _digits(value)
    sign = minus if value < 0 else ""
    point = len(digits) + exp            # digits before the decimal point (can be <= 0)
    if point > MAX_PLAIN_DIGITS or point < -8:
        if len(digits) > SIGNIFICANT:    # powers of ten are for reading at a glance: round the tail
            m, _ = _round_to(value, SIGNIFICANT)
            digits = str(m).rstrip("0") or "0"
        mant = digits[0] + ("." + digits[1:] if len(digits) > 1 else "")
        e = point - 1
        return f"{sign}{mant}e{'+' if e >= 0 else minus}{abs(e)}"
    if exp >= 0:
        whole, frac = digits + "0" * exp, ""
    elif point > 0:
        whole, frac = digits[:point], digits[point:]
    else:
        whole, frac = "0", "0" * (-point) + digits
    if group:
        whole = _group(whole)
    return sign + whole + ("." + frac if frac else "")


def shown_exactly(value: Fraction) -> bool:
    """True when what the display shows IS the value, with nothing rounded away."""
    value = Fraction(value)
    if value == 0:
        return True
    text = plain_number(value)
    mant, _, e = text.partition("e")
    return Fraction(mant) * Fraction(10) ** int(e or 0) == value


def format_number(value: Fraction, group: bool = False) -> str:
    """For the display: real minus sign, optional thousands commas. 1/3 -> 0.3333333333333333."""
    return _render(Fraction(value), group, MINUS)


def plain_number(value: Fraction) -> str:
    """For the clipboard and files: ASCII minus, no commas. Rounded exactly like the display."""
    return _render(Fraction(value), False, "-")


def as_fraction_text(value: Fraction, max_denominator: int = 1_000_000) -> str:
    """'1/3' for a result whose decimal form never ends and whose fraction is short enough
    to be worth showing; otherwise ''. Mixed numbers are not used: 7/3, not 2 1/3."""
    value = Fraction(value)
    if is_exact_decimal(value) or value.denominator > max_denominator:
        return ""
    if len(str(abs(value.numerator))) > 12:
        return ""
    sign = MINUS if value < 0 else ""
    return f"{sign}{abs(value.numerator)}/{value.denominator}"
