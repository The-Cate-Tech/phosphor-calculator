# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Arithmetic by hand: one operation at a time, in the order school teaches it.

Brackets first, then powers and roots, then × and ÷ from the left, then + and − from the
left. Fractions get a common denominator before they are added. After every step the whole
line is worked out again and must still have the value the problem started with.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from math import gcd

from .. import markup as mk
from ..basic import CalcError
from ..formatting import MINUS, is_exact_decimal
from ..scientific import _Close, apply, evaluate_scientific, power
from .reader import Bin, Const, Fn, Group, Neg, Num, Pct, Raw, number, write

MAX_STEPS = 60
_WORDS = {"+": "Add", "-": "Subtract", "*": "Multiply", "/": "Divide"}


def _val(t) -> Fraction | None:
    if isinstance(t, Num):
        return _Close(t.value) if t.close else t.value
    if isinstance(t, Raw):
        return Fraction(t.top, t.bottom)
    if isinstance(t, Group):
        return _val(t.a)
    return None


def _num(v: Fraction) -> Num:
    return Num(Fraction(v), "", isinstance(v, _Close))


def value(t, degrees: bool) -> Fraction:
    """The whole tree's value, worked out independently of the steps."""
    v = _val(t)
    if v is not None:
        return v
    if isinstance(t, Const):
        return _Close(evaluate_scientific("\u03c0" if t.name == "pi" else "\u212f").value)
    if isinstance(t, Group):
        return value(t.a, degrees)
    a = value(t.a, degrees)
    if isinstance(t, Neg):
        return _keep(-a, a)
    if isinstance(t, Pct):
        return _keep(a / 100, a)
    if isinstance(t, Fn):
        return apply(t.name, a, degrees, None)
    if t.op in "+-" and isinstance(t.b, Pct):
        b = value(t.b.a, degrees)
        b = _keep(a * b / 100, a, b)
    else:
        b = value(t.b, degrees)
    if t.op == "^":
        return power(a, b)
    if t.op == "/" and b == 0:
        raise CalcError("Cannot divide by zero.")
    r = a + b if t.op == "+" else a - b if t.op == "-" else a * b if t.op == "*" else a / b
    return _keep(r, a, b)


def _keep(r, *made_from):
    """A result is close when anything it was made from is."""
    return _Close(r) if any(isinstance(v, _Close) for v in made_from) else r


def _ready(t, depth=0, path=()):
    """Every operation whose numbers are all known: (bracket depth, priority, -order, path)."""
    out = []
    if isinstance(t, Group):
        return _ready(t.a, depth + 1, path + ("a",))
    if isinstance(t, Const):
        return [(depth, 5, path)]
    if isinstance(t, Fn):
        return [(depth + 1, 4, path)] if _val(t.a) is not None else _ready(t.a, depth + 1, path + ("a",))
    if isinstance(t, (Neg, Pct)):
        if _val(t.a) is not None:
            return [(depth, 5 if isinstance(t, Neg) else 3, path)]
        return _ready(t.a, depth, path + ("a",))
    if isinstance(t, Bin):
        inner = depth + 1 if t.op == "^" else depth
        left, right = _val(t.a) is not None, _val(t.b) is not None
        pct = t.op in "+-" and isinstance(t.b, Pct) and _val(t.b.a) is not None
        if left and (right or pct):
            return [(depth, {"^": 4, "*": 2, "/": 2, "+": 1, "-": 1}[t.op], path)]
        if not left:
            out += _ready(t.a, depth, path + ("a",))
        if not right and not pct:
            out += _ready(t.b, inner, path + ("b",))
    return out


def _get(t, path):
    for k in path:
        t = getattr(t, k)
    return t


def _put(t, path, new):
    if not path:
        return new
    return replace(t, **{path[0]: _put(getattr(t, path[0]), path[1:], new)})


def _tidy(t):
    """Take brackets off lone numbers and settle signs, as anyone would without calling it a step."""
    if isinstance(t, Group):
        a = _tidy(t.a)
        return a if isinstance(a, (Num, Raw)) else replace(t, a=a)
    if isinstance(t, Neg):
        a = _tidy(t.a)
        if isinstance(a, Num):
            return Num(-a.value, "", a.close)
        return replace(t, a=a)
    if isinstance(t, (Pct, Fn)):
        return replace(t, a=_tidy(t.a))
    if isinstance(t, Bin):
        a, b = _tidy(t.a), _tidy(t.b)
        if t.op in "+-" and isinstance(b, Num) and b.value < 0:          # 5 + -3 is written 5 − 3
            return Bin("-" if t.op == "+" else "+", a, Num(-b.value, "", b.close))
        return replace(t, a=a, b=b)
    return t


def _settle_fractions(t):
    """In fraction working, 1/2 is already a number, not a division waiting to be done."""
    if isinstance(t, Bin):
        a, b = _settle_fractions(t.a), _settle_fractions(t.b)
        va, vb = _val(a), _val(b)
        if t.op == "/" and isinstance(a, Num) and isinstance(b, Num) and vb and va.denominator == vb.denominator == 1 \
                and not (a.close or b.close) and gcd(va.numerator, vb.numerator) == 1 and vb > 0:
            return Num(va / vb)
        return replace(t, a=a, b=b)
    if hasattr(t, "a"):
        return replace(t, a=_settle_fractions(t.a))
    return t


def _do(t, fr: bool, degrees: bool):
    """Do one operation. Returns (new tree, note)."""
    def s(v):
        return mk.to_text(number(Fraction(v), isinstance(v, _Close), fr))

    if isinstance(t, Const):
        v = value(t, degrees)
        return _num(v), f"{'π' if t.name == 'pi' else 'ℯ'} is about {s(v)}"
    if isinstance(t, Neg):
        return _num(value(t, degrees)), "Take the minus sign in"
    if isinstance(t, Pct):
        v = _val(t.a)
        return _num(value(t, degrees)), f"{s(v)}% means {s(v)} ÷ 100 = {s(v / 100)}"
    if isinstance(t, Fn):
        x = _val(t.a)
        r = apply(t.name, x, degrees, None)
        eq = "≈" if isinstance(r, _Close) else "="
        if t.name == "sqrt":
            return _num(r), f"Square root: √{s(x)} {eq} {s(r)}"
        if t.name == "abs":
            return _num(r), f"Distance from zero: |{s(x)}| = {s(r)}"
        unit = "°" if degrees and t.name in ("sin", "cos", "tan") else ""
        return _num(r), f"{t.name}({s(x)}{unit}) {eq} {s(r)}"
    a = _val(t.a)
    if t.op in "+-" and isinstance(t.b, Pct):
        p = _val(t.b.a)
        return replace(t, b=_num(_keep(a * p / 100, a, p))), f"{s(p)}% of {s(a)} is {s(a * p / 100)}"
    b = _val(t.b)
    r = value(t, degrees)
    exact = not isinstance(r, _Close)
    eq = "=" if exact else "≈"
    if t.op == "^":
        if b.denominator == 1 and 2 <= b <= 6 and exact and a.denominator == 1:
            return _num(r), f"Power: {s(a)}^{s(b)} = {' × '.join([f'({s(a)})' if a < 0 else s(a)] * int(b))} = {s(r)}"
        return _num(r), f"Power: {s(a)}^({s(b)}) {eq} {s(r)}"
    if fr and exact:
        if t.op in "+-" and (a.denominator != 1 or b.denominator != 1):
            if isinstance(t.a, Raw) or isinstance(t.b, Raw) or a.denominator == b.denominator:
                d = t.a.bottom if isinstance(t.a, Raw) else a.denominator
                top = int(a * d + b * d if t.op == "+" else a * d - b * d)
                then = f", then simplify: {_t(top)}/{d} = {s(r)}" if gcd(top, d) != 1 else ""
                return _num(r), "Same denominator, so " + ("add" if t.op == "+" else "subtract") + " the tops" + then
            d = a.denominator * b.denominator // gcd(a.denominator, b.denominator)
            return replace(t, a=Raw(int(a * d), d), b=Raw(int(b * d), d)), f"Give both a common denominator: {d}"
        if t.op == "*" and (a.denominator != 1 or b.denominator != 1):
            top, bottom = a.numerator * b.numerator, a.denominator * b.denominator
            then = f", then simplify: {_t(top)}/{bottom} = {s(r)}" if gcd(top, bottom) != 1 else ""
            return _num(r), "Multiply the tops and multiply the bottoms" + then
        if t.op == "/" and b.denominator != 1:
            flipped = 1 / b
            return Bin("*", t.a, _num(flipped)), f"To divide by a fraction, turn it over and multiply: ÷ {s(b)} becomes × {s(flipped)}"
        if t.op == "/" and r.denominator != 1:
            if a.denominator != 1:
                return Bin("*", t.a, _num(1 / b)), f"Dividing by {s(b)} is multiplying by {s(1 / b)}"
            return _num(r), f"Simplify: {s(a)}/{s(b)} = {s(r)}"
    sign = {"+": "+", "-": MINUS, "*": "×", "/": "÷"}[t.op]
    bs = f"({s(b)})" if b < 0 else s(b)
    return _num(r), f"{_WORDS[t.op]}: {s(a)} {sign} {bs} {eq} {s(r)}"


def _t(n: int) -> str:
    return str(n).replace("-", MINUS)


def _any(t, test) -> bool:
    return test(t) or any(_any(getattr(t, k), test) for k in ("a", "b") if getattr(t, k, None) is not None)


def _divisions_all_end(t) -> bool:
    if isinstance(t, Bin) and t.op == "/":
        a, b = _val(t.a), _val(t.b)
        if a is not None and b is not None and b != 0 and not is_exact_decimal(a / b):
            return False
    return all(_divisions_all_end(getattr(t, k)) for k in ("a", "b") if getattr(t, k, None) is not None)


def work(tree, degrees: bool, decimals_typed: bool):
    """[(note, markup)], the final value, and whether it is exact. Raises CalcError."""
    want = value(tree, degrees)
    divides = _any(tree, lambda t: isinstance(t, Bin) and t.op == "/")
    close = isinstance(want, _Close)
    fr = divides and not close and not decimals_typed and (want.denominator != 1 or not _divisions_all_end(tree))
    first = write(tree, fr)
    t = _tidy(tree)
    if fr:
        t = _settle_fractions(t)
    out = []
    shown = first
    while _val(t) is None:
        if len(out) >= MAX_STEPS:
            raise CalcError("That takes too many steps to write out.")
        ready = _ready(t)
        first_up = max(r[:2] for r in ready)                    # deepest brackets, then priority
        path = min(r[2] for r in ready if r[:2] == first_up)    # then leftmost: "a" sorts before "b"
        new, note = _do(_get(t, path), fr, degrees)
        t = _tidy(_put(t, path, new))
        now = value(t, degrees)
        if abs(now - want) > abs(want) * Fraction(1, 10 ** 40) + Fraction(1, 10 ** 40):
            raise AssertionError("a step changed the value")            # core.solve then shows no steps
        m = write(t, fr)
        if m != shown:
            out.append((note, m))
            shown = m
    return first, out, want, not close
