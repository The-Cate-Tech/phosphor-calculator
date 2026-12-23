# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Equations by hand: linear, quadratic, and two linear equations with two unknowns.

Each function gives (steps, answers), where answers are SymPy values. core.solve puts the
answers back into the original equation, and into every line shown, before anything is
displayed.
"""

from __future__ import annotations

from math import gcd, isqrt

import sympy as sp

from .. import markup as mk
from .symbols import show

EQ, MINUS = " = ", "\u2212"


def _lin(a, x, b, dec):
    return show(a * x + b, dec)


def _terms(m):
    return [sorted(side.replace(f" {MINUS} ", f" + {MINUS}").split(" + ")) for side in mk.to_text(m).split(EQ)]


def _side_lines(L, R, x, dec, given):
    """Clear fractions and expand, saying so only when it changes something."""
    steps = []
    now = given
    coeffs = [c for side in (L, R) for c in sp.Poly(sp.expand(side), x).all_coeffs()]
    clear = sp.ilcm(*[c.q for c in coeffs]) if coeffs else 1
    if clear != 1 and not dec:
        L, R = sp.expand(L * clear), sp.expand(R * clear)
        m = mk.row(show(L, dec), EQ, show(R, dec))
        steps.append((f"Multiply both sides by {clear} to clear the fractions", m, sp.Eq(L, R, evaluate=False)))
        now = m
    L2, R2 = sp.expand(L), sp.expand(R)
    m = mk.row(show(L2, dec), EQ, show(R2, dec))
    if _terms(m) != _terms(now):                    # 3 \u2212 2x and \u22122x + 3 are the same terms: not a step
        steps.append(("Multiply out and collect like terms on each side", m, sp.Eq(L2, R2, evaluate=False)))
    return steps, L2, R2


def linear(L, R, x, dec, given):
    steps, L, R = _side_lines(L, R, x, dec, given)
    a, b = L.coeff(x, 1), L.coeff(x, 0)
    c, d = R.coeff(x, 1), R.coeff(x, 0)
    if a == 0 and c != 0:                       # 11 = 2x + 3: easier to read the other way round
        a, b, c, d = c, d, a, b
        steps.append(("Swap the sides, so the letter is on the left", mk.row(_lin(a, x, b, dec), EQ, show(d, dec)),
                      sp.Eq(a * x + b, d, evaluate=False)))

    def verb(v, what):
        return f"Subtract {mk.to_text(show(what * v, dec))} from both sides" if v > 0 else \
            f"Add {mk.to_text(show(-what * v, dec))} to both sides"
    if c != 0:
        a, note = a - c, verb(c, x)
        steps.append((note, mk.row(_lin(a, x, b, dec), EQ, show(d, dec)), sp.Eq(a * x + b, d, evaluate=False)))
    if a == 0:
        if b == d:
            return steps, "all"
        return steps, "none"
    if b != 0:
        d, note = d - b, verb(b, sp.Integer(1))
        steps.append((note, mk.row(show(a * x, dec), EQ, show(d, dec)), sp.Eq(a * x, d, evaluate=False)))
    ans = d / a
    if a != 1:
        if a == -1:
            note = "Change the sign of both sides"
        elif a.q != 1 and not dec:
            note = f"Multiply both sides by {mk.to_text(show(1 / a, dec))}"
        else:
            note = f"Divide both sides by {mk.to_text(show(a, dec))}"
        steps.append((note, mk.row(x.name, EQ, show(ans, dec)), sp.Eq(x, ans, evaluate=False)))
    return steps, [ans]


def quadratic(L, R, x, dec, given, method):
    """method: "roots", "factor", "formula", "square" or "" to pick the shortest that works."""
    steps, L, R = _side_lines(L, R, x, dec, given)
    P = sp.expand(L - R)
    if P.coeff(x, 1) == 0 and P.coeff(x, 0) != 0 and method in ("", "roots"):
        return _roots(steps, L, R, P, x, dec)

    def line(note, expr, right=0):
        steps.append((note, mk.row(show(expr, dec) if not isinstance(expr, list) else expr, EQ,
                                   show(sp.sympify(right), dec)), None))

    def eq(expr, right=0):
        n, m, _ = steps[-1]
        steps[-1] = (n, m, sp.Eq(expr, right, evaluate=False))
    if R != 0:
        line("Bring everything to one side", P)
        eq(P)
    a, b, c = (P.coeff(x, i) for i in (2, 1, 0))
    if not dec:
        g = sp.igcd(*[int(v) for v in (a, b, c)])
        if a < 0:
            g = -g
        if g not in (0, 1):
            a, b, c = a / g, b / g, c / g
            P = sp.expand(P / g)
            line(f"Divide everything by {g}" if g != -1 else "Change every sign", P)
            eq(P)
    disc = b * b - 4 * a * c
    roots = [(-b - sp.sqrt(disc)) / (2 * a), (-b + sp.sqrt(disc)) / (2 * a)]
    roots = [sp.radsimp(sp.simplify(r)) for r in roots]
    if a < 0 and disc > 0:
        roots.reverse()
    whole = not dec and disc >= 0 and isqrt(int(disc)) ** 2 == disc
    can = _can(whole, b, c)
    if method not in can:
        method = "factor" if whole else "formula"
    if method == "factor":
        _factor(steps, line, eq, x, int(a), int(b), int(c), roots, dec)
    elif method == "formula":
        _formula(steps, x, a, b, c, disc, roots, dec)
    else:
        _square(steps, line, eq, x, a, b, c, disc, roots, dec)
    return steps, (roots[:1] if disc == 0 else roots), method, can, disc


def _can(whole, b, c):
    """The methods worth offering. With no x term, completing the square is taking square roots."""
    return (["roots"] if b == 0 and c != 0 else []) + (["factor"] if whole else []) + ["formula"] + (["square"] if b != 0 else [])


def _roots(steps, L, R, P, x, dec):
    """No x term: x\u00b2 on one side, a number on the other, and square roots of both."""
    a, c = P.coeff(x, 2), P.coeff(x, 0)

    def line(note, left, right):
        steps.append((note, mk.row(show(left, dec), EQ, show(right, dec)), sp.Eq(left, right, evaluate=False)))
    if L.is_number and sp.expand(R + a * x ** 2) == 0:
        a, c = -a, -c
        line("Swap the sides", a * x ** 2, L)
    elif sp.expand(L - a * x ** 2) != 0 or not R.is_number:
        line(f"{x.name}\u00b2 on the left, the numbers on the right", a * x ** 2, -c)
    k = -c / a
    if a != 1:
        line(f"Divide both sides by {mk.to_text(show(a, dec))}" if a != -1 else "Change both signs", x ** 2, k)
    roots = [-sp.sqrt(k), sp.sqrt(k)]
    whole = not dec and k > 0 and sp.sqrt(k).is_Rational
    disc = -4 * a * c
    if k > 0:
        steps.append(("Take the square root of both sides, plus and minus",
                      mk.row(x.name, EQ, "\u00b1", mk.sqrt(show(k, dec))), None))
        steps.append(("Write the two answers", _answers(x, roots, dec), None))
    return steps, roots, "roots", _can(whole, sp.Integer(0), c), disc


def _answers(x, roots, dec):
    parts = []
    for r in roots:
        parts += [" or " if parts else "", mk.row(x.name, EQ, show(r, dec))]
    return mk.row(*parts)


def _factor(steps, line, eq, x, a, b, c, roots, dec):
    X = x.name
    if c == 0 and b == 0:
        steps.append(("Only 0 squared is 0", mk.row(X, EQ, "0"), None))
        return
    if c == 0:
        g = gcd(a, b)
        out = mk.row(show(g * x, dec), mk.paren(show(a // g * x + b // g, dec)))
        steps.append((f"Both terms share {mk.to_text(show(g * x, dec))}: take it out", mk.row(out, EQ, "0"),
                      sp.Eq(g * x * (a // g * x + b // g), 0, evaluate=False)))
    else:
        r1, r2 = roots
        p1, p2 = r1.q * x - r1.p, r2.q * x - r2.p       # a = q1 q2 because the content is 1
        if b == 0:
            note = "A difference of two squares: u² − v² = (u − v)(u + v)"
        elif a == 1:
            m, n = -r1, -r2
            note = f"Find two numbers that multiply to {_t(c)} and add to {_t(b)}: {_t(m)} and {_t(n)}"
        else:
            m = -r1.p * r2.q
            n = b - m
            note = f"Find two numbers that multiply to {_t(a)} × {_p(c)} = {_t(a * c)} and add to {_t(b)}: {_t(m)} and {_t(n)}"
            split = mk.row(show(a * x ** 2, dec), _signed(m, x, dec), _signed(n, x, dec), _signed(c, sp.Integer(1), dec))
            steps.append((note, mk.row(split, EQ, "0"), None))
            note = "Group and take out what each pair shares"
        if p1 == p2:
            m = mk.sup(mk.paren(show(p1, dec)), "2")
            note = note if a != 1 else note + ", the same number twice"
        else:
            m = mk.row(mk.paren(show(p1, dec)), mk.paren(show(p2, dec)))
        steps.append((note, mk.row(m, EQ, "0"), sp.Eq(p1 * p2, 0, evaluate=False)))
    rs = roots[:1] if roots[0] == roots[1] else roots
    if c == 0:
        parts = [mk.row(show(sp.gcd(a, b) * x, dec), EQ, "0"), " or ",
                 mk.row(show(a // gcd(a, b) * x + b // gcd(a, b), dec), EQ, "0")]
    else:
        parts = []
        for r in rs:
            parts += [" or " if parts else "", mk.row(show(r.q * x - r.p, dec), EQ, "0")]
    steps.append(("A product is zero only when one of its parts is zero", mk.row(*parts), None))
    steps.append(("Solve each one", _answers(x, rs, dec), None))


def _t(v):
    return str(v).replace("-", MINUS)


def _p(v):
    return f"({_t(v)})" if v < 0 else _t(v)


def _signed(k, x, dec):
    m = show(abs(sp.sympify(k)) * x, dec)
    return mk.row(f" {MINUS} " if k < 0 else " + ", m)


def _nm(v, dec):
    m = show(v, dec)
    return mk.paren(m) if v < 0 else m


def _formula(steps, x, a, b, c, disc, roots, dec):
    X = x.name
    pm = " \u00b1 "
    steps.append((f"Use the quadratic formula with a = {mk.to_text(show(a, dec))}, b = {mk.to_text(show(b, dec))}, "
                  f"c = {mk.to_text(show(c, dec))}",
                  mk.row(X, EQ, mk.frac(mk.row(f"{MINUS}b", pm, mk.sqrt(mk.row(mk.sup("b", "2"), f" {MINUS} 4ac"))), "2a")), None))
    steps.append(("Put the numbers in",
                  mk.row(X, EQ, mk.frac(mk.row(MINUS, _nm(b, dec), pm, mk.sqrt(mk.row(
                      mk.sup(_nm(b, dec), "2"), f" {MINUS} 4 × ", _nm(a, dec), " × ", _nm(c, dec)))),
                      mk.row("2 × ", _nm(a, dec)))), None))
    steps.append((f"Under the root: {mk.to_text(show(b * b, dec))} {MINUS} {_p2(4 * a * c, dec)} = {mk.to_text(show(disc, dec))}",
                  mk.row(X, EQ, mk.frac(mk.row(show(-b, dec), pm, mk.sqrt(show(disc, dec))), show(2 * a, dec))), None))
    if disc < 0:
        return
    s = sp.sqrt(disc)
    if disc == 0:
        steps.append(("The root is 0, so both answers are the same", _answers(x, roots[:1], dec), None))
        return
    if s.is_Rational:
        steps.append((f"√{mk.to_text(show(disc, dec))} = {mk.to_text(show(s, dec))}",
                      mk.row(X, EQ, mk.frac(mk.row(show(-b, dec), pm, show(s, dec)), show(2 * a, dec))), None))
        steps.append(("Work out the − and the + separately", _answers(x, roots, dec), None))
        return
    simple = mk.row(X, EQ, mk.frac(mk.row(show(-b, dec), pm, show(s, dec)), show(2 * a, dec)))
    if s != sp.Pow(disc, sp.Rational(1, 2), evaluate=False):
        steps.append((f"Simplify the root: √{mk.to_text(show(disc, dec))} = {mk.to_text(show(s, dec))}", simple, None))
    steps.append(("Simplify, and write the two answers", _answers(x, roots, dec), None))


def _p2(v, dec):
    t = mk.to_text(show(v, dec))
    return f"({t})" if v < 0 else t


def _square(steps, line, eq, x, a, b, c, disc, roots, dec):
    X = x.name
    if a != 1:
        b, c = b / a, c / a
        e = x ** 2 + b * x + c
        line(f"Divide everything by {mk.to_text(show(a, dec))}, so x² stands alone".replace("x²", f"{X}²"), e)
        eq(e)
    if c != 0:
        steps.append((("Subtract" if c > 0 else "Add") + f" {mk.to_text(show(abs(c), dec))} " +
                      ("from" if c > 0 else "to") + " both sides",
                      mk.row(show(x ** 2 + b * x, dec), EQ, show(-c, dec)), sp.Eq(x ** 2 + b * x, -c, evaluate=False)))
    h = b / 2
    k = h * h - c
    if b != 0:
        steps.append((f"Half of {mk.to_text(show(b, dec))} is {mk.to_text(show(h, dec))}, and its square is "
                      f"{mk.to_text(show(h * h, dec))}: add that to both sides",
                      mk.row(show(x ** 2 + b * x, dec), " + ", show(h * h, dec), EQ, show(k, dec)),
                      sp.Eq(x ** 2 + b * x + h * h, k, evaluate=False)))
        steps.append(("The left side is now a perfect square",
                      mk.row(mk.sup(mk.paren(show(x + h, dec)), "2"), EQ, show(k, dec)), sp.Eq((x + h) ** 2, k, evaluate=False)))
    if k < 0:
        return
    root = show(sp.sqrt(k), dec)
    if k == 0:
        steps.append(("Only 0 squared is 0", _answers(x, roots[:1], dec), None))
        return
    steps.append(("Take the square root of both sides, plus and minus",
                  mk.row(show(x + h, dec), EQ, "\u00b1", root), None))
    steps.append(("Write the two answers", _answers(x, roots, dec), None))


def system(eqs, xs, dec):
    """Two linear equations in two unknowns, by elimination."""
    x, y = xs
    steps = []

    def eqm(A, B, C):
        return mk.row(show(A * x + B * y, dec), EQ, show(C, dec))
    rows = []
    for i, (L, R) in enumerate(eqs, 1):
        d = sp.expand(L - R)
        A, B, C = d.coeff(x, 1).subs(y, 0), d.coeff(y, 1).subs(x, 0), -d.subs({x: 0, y: 0})
        m = sp.ilcm(*[v.q for v in (A, B, C)]) if not dec else 1
        A, B, C = A * m, B * m, C * m
        if A < 0 or A == 0 and B < 0:
            A, B, C = -A, -B, -C
        rows.append((A, B, C))
        if A == 0 and B == 0:
            return steps, "none" if C != 0 else "all"
        steps.append((f"Equation {i}, letters on the left", eqm(A, B, C), sp.Eq(A * x + B * y, C, evaluate=False)))
    (a1, b1, c1), (a2, b2, c2) = rows
    det = a1 * b2 - a2 * b1
    if det == 0:
        return steps, "all" if a1 * c2 == a2 * c1 and b1 * c2 == b2 * c1 else "none"
    Y = (a1 * c2 - a2 * c1) / det
    X = (c1 * b2 - c2 * b1) / det

    def finish(first, second, fv, sv, coef_row):
        A, B, C = coef_row
        fa, fb = (A, B) if first is x else (B, A)      # first is known; fb multiplies second
        rest = C - fa * fv
        steps.append((f"Put {first.name} = {mk.to_text(show(fv, dec))} back into an equation",
                      mk.row(show(fb * second, dec), _signed(fa * fv, sp.Integer(1), dec) if fa * fv != 0 else "",
                             EQ, show(C, dec)), None))
        steps.append((f"Solve for {second.name}", mk.row(second.name, EQ, show(rest / fb, dec)), sp.Eq(second, sv, evaluate=False)))
    # an equation that already has only one letter
    for i, (A, B, _C) in enumerate(rows):
        if A == 0 or B == 0:
            first, fv = (y, Y) if A == 0 else (x, X)
            second, sv = (x, X) if first is y else (y, Y)
            steps.append((f"Equation {i + 1} has only {first.name} in it", mk.row(first.name, EQ, show(fv, dec)),
                          sp.Eq(first, fv, evaluate=False)))
            finish(first, second, fv, sv, rows[1 - i])
            return steps, [X, Y]
    if dec:
        k1, k2 = a2, a1
    else:
        l = sp.ilcm(a1, a2)
        k1, k2 = l / a1, l / a2
    names = []
    for i, k in ((0, k1), (1, k2)):
        A, B, C = rows[i]
        if k != 1:
            steps.append((f"Multiply equation {i + 1} by {mk.to_text(show(k, dec))}, so the {x.name} terms match",
                          eqm(A * k, B * k, C * k), sp.Eq(A * k * x + B * k * y, C * k, evaluate=False)))
        names.append((A * k, B * k, C * k))
    (p1, q1, r1), (p2, q2, r2) = names
    if q1 - q2 < 0:
        note, q, r = "Subtract the first from the second: the %s terms cancel", q2 - q1, r2 - r1
    else:
        note, q, r = "Subtract the second from the first: the %s terms cancel", q1 - q2, r1 - r2
    steps.append((note % x.name, mk.row(show(q * y, dec), EQ, show(r, dec)), sp.Eq(q * y, r, evaluate=False)))
    if q != 1:
        steps.append((f"Divide both sides by {mk.to_text(show(q, dec))}", mk.row(y.name, EQ, show(Y, dec)), sp.Eq(y, Y, evaluate=False)))
    finish(y, x, Y, X, rows[0])
    return steps, [X, Y]
