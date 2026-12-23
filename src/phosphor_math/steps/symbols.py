# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Between the reader's tree, SymPy, and written maths."""

from __future__ import annotations

from fractions import Fraction

import sympy as sp

from .. import markup as mk
from ..basic import CalcError
from ..formatting import MINUS, format_number, is_exact_decimal
from .reader import Bin, Const, Fn, Group, Neg, Num, Pct, Var

_FN = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
       "ln": sp.log, "exp": sp.exp, "sqrt": sp.sqrt, "abs": sp.Abs, "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh}


def symbol(name: str):
    return sp.Symbol(name, real=True)


def to_sympy(t):
    if isinstance(t, Num):
        return sp.Rational(t.value.numerator, t.value.denominator)
    if isinstance(t, Var):
        return symbol(t.name)
    if isinstance(t, Const):
        return sp.pi if t.name == "pi" else sp.E
    if isinstance(t, Group):
        return to_sympy(t.a)
    if isinstance(t, Neg):
        return -to_sympy(t.a)
    if isinstance(t, Pct):
        return to_sympy(t.a) / 100
    if isinstance(t, Fn):
        a = to_sympy(t.a)
        return sp.log(a) / sp.log(10) if t.name == "log" else _FN[t.name](a)
    assert isinstance(t, Bin)
    a, b = to_sympy(t.a), to_sympy(t.b)
    if t.op in "+-" and isinstance(t.b, Pct):
        b = a * b
    if t.op == "/" and b == 0:
        raise CalcError("Cannot divide by zero.")
    if t.op == "^":
        if a == 0 and b.is_number and not b.is_positive:
            raise CalcError("0 to the power 0 has no agreed value." if b == 0 else "Cannot divide by zero.")
        if a.is_number and b.is_number and abs(sp.N(b, 5)) > 1000:
            raise CalcError("That power is too large for worked steps.")
    return {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b, "^": lambda: a ** b}[t.op]()


def _rat(r, dec):
    v = Fraction(int(r.p), int(r.q))
    if v.denominator == 1 or dec and is_exact_decimal(v) and len(format_number(v)) <= 16:
        return format_number(v).replace(MINUS, "")
    return mk.frac(str(abs(v.numerator)), str(v.denominator))


_NAMES = {"Abs": None, "log": "ln", "asin": "arcsin", "acos": "arccos", "atan": "arctan"}


def show(e, dec: bool = False):
    """A SymPy expression as written maths. `dec`: write 0.5, not 1/2 (the problem used decimals)."""
    e = sp.sympify(e)
    if e.is_Add:
        parts = []
        terms = list(e.as_ordered_terms())
        if not e.free_symbols:                            # −2 + √5, the way the formula gives it
            terms.sort(key=lambda t: not t.is_Rational)
        if e.free_symbols and terms[0].could_extract_minus_sign() and any(not t.could_extract_minus_sign() for t in terms):
            k = next(i for i, t in enumerate(terms) if not t.could_extract_minus_sign())
            if not terms[0].free_symbols:                 # −1 + x reads better as x − 1
                terms.insert(0, terms.pop(k))
        for i, t in enumerate(terms):
            neg = t.could_extract_minus_sign()
            m = show(-t if neg else t, dec)
            if i == 0:
                parts.append(mk.row(MINUS, m) if neg else m)
            else:
                parts += [f" {MINUS} " if neg else " + ", m]
        return mk.row(*parts)
    if e.is_Rational:
        m = _rat(e, dec)
        return mk.row(MINUS, m) if e < 0 else m
    if e.is_Symbol:
        return e.name
    if e == sp.pi:
        return "\u03c0"
    if e == sp.E:
        return "\u212f"
    if e == sp.I:
        return "i"
    if e.is_Mul:
        if e.could_extract_minus_sign():
            m = show(-e, dec)
            return mk.row(MINUS, mk.paren(m) if (-e).is_Add else m)
        coeff, rest = e.as_coeff_Mul()
        num, den = rest.as_numer_denom() if not dec or rest.has(sp.Pow) else (rest, sp.Integer(1))
        if den.is_number and num.is_Add and coeff == 1 and den == 1:
            return show(num, dec)
        cp, cq = sp.Integer(coeff.p), sp.Integer(coeff.q)
        if dec and is_exact_decimal(Fraction(int(coeff.p), int(coeff.q))):
            cp, cq = coeff, sp.Integer(1)
        bottom = _product(cq, den, dec)
        top = _product(cp, num, dec)
        if cq == 1 and den == 1:
            return top
        return mk.frac(top, bottom)
    if e.is_Pow:
        b, x = e.base, e.exp
        if x.is_Rational and x < 0:
            return mk.frac("1", show(b ** -x, dec))
        if x == sp.Rational(1, 2):
            return mk.sqrt(show(b, dec))
        base = show(b, dec)
        if b.is_Add or b.is_Mul or b.is_Pow or b.is_Function or b.is_Rational and (b.q != 1 or b < 0):
            if b.is_Function and b.func is not sp.Abs and x.is_Integer:
                return mk.row(mk.sup(_NAMES.get(b.func.__name__, b.func.__name__), show(x, dec)), mk.paren(show(b.args[0], dec)))
            base = mk.paren(base)
        return mk.sup(base, show(x, dec))
    if isinstance(e, sp.exp):
        return mk.sup("\u212f", show(e.args[0], dec))
    if isinstance(e, sp.Abs):
        return mk.row("|", show(e.args[0], dec), "|")
    if e.is_Function and len(e.args) == 1:
        n = e.func.__name__
        if n in ("sin", "cos", "tan", "sec", "csc", "cot", "log", "asin", "acos", "atan", "sinh", "cosh", "tanh"):
            return mk.row(_NAMES.get(n, n), mk.paren(show(e.args[0], dec)))
    raise CalcError("The answer uses functions P-Calc can't write yet.")


def _product(c, rest, dec):
    """c × rest without a sign where none is needed: 2x, 3(x + 1), 5√2."""
    if rest == 1:
        return show(c, dec)
    factors = sp.Mul.make_args(rest)

    def rank(f):
        if f.is_number:
            return (0, "")
        if f.is_Symbol or f.is_Pow and f.base.is_Symbol:
            return (1, str(f))
        if f.is_Pow or isinstance(f, sp.exp):
            return (3 if f.has(sp.exp) or f.base == sp.E else 2, str(f))
        return (4 if f.is_Function else 2, str(f))
    parts = []
    lead = show(c, dec) if c != 1 else ""
    if lead:
        parts.append(lead)
    for f in sorted(factors, key=rank):
        m = show(f, dec)
        if f.is_Add and len(factors) + (1 if lead else 0) > 1:
            m = mk.paren(m)
        first = mk.to_text(m)[:1]
        if parts and (first.isdigit() or isinstance(m, list) and m[0] == "frac"
                      or isinstance(m, list) and m[0] == "sup" and first.isdigit()):
            parts.append(" \u00d7 ")
        elif parts and f.has(sp.Function) and first.isalpha() and len(mk.to_text(m)) > 3:
            parts.append("\u2009")                   # x sin(x), not xsin(x)
        parts.append(m)
    return mk.row(*parts)
