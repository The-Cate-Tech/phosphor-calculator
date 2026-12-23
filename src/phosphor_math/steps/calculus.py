# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Derivatives rule by rule, and integrals by the rules SymPy's own hand-solver finds."""

from __future__ import annotations

import sympy as sp

from .. import markup as mk
from .symbols import show

EQ = " = "


class NoSteps(Exception):
    """No hand method is known here: give the answer without steps."""


def ddx(e, x, dec):
    m = show(e, dec)
    return mk.row(mk.frac("d", f"d{x.name}"), mk.paren(m))


_TABLE = {sp.sin: ("sin", sp.cos), sp.cos: ("cos", lambda u: -sp.sin(u)), sp.tan: ("tan", lambda u: 1 / sp.cos(u) ** 2),
          sp.log: ("ln", lambda u: 1 / u), sp.asin: ("arcsin", lambda u: 1 / sp.sqrt(1 - u ** 2)),
          sp.acos: ("arccos", lambda u: -1 / sp.sqrt(1 - u ** 2)), sp.atan: ("arctan", lambda u: 1 / (1 + u ** 2)),
          sp.sinh: ("sinh", sp.cosh), sp.cosh: ("cosh", sp.sinh), sp.tanh: ("tanh", lambda u: 1 / sp.cosh(u) ** 2)}


def derivative(e, x, dec):
    """Steps [(note, markup, (expr, its derivative))] and the final answer."""
    steps = []

    def say(note, e, r):
        steps.append((note, mk.row(ddx(e, x, dec), EQ, show(r, dec)), (e, r)))
        return r

    def d(e):
        if len(steps) > 40:
            raise NoSteps
        if not e.has(x):
            return sp.Integer(0)
        if e == x:
            return sp.Integer(1)
        if e.is_Add:
            r = sp.Add(*[d(t) for t in e.as_ordered_terms()])
            return say("Sum rule: add up the derivatives of the terms", e, r)
        c, rest = e.as_independent(x, as_Add=False)
        if c != 1:
            inner = d(rest)
            return say(f"Constant multiple: keep the {mk.to_text(show(c, dec))} and multiply", e, sp.expand_mul(c * inner))
        num, den = e.as_numer_denom()
        if den.has(x) and num.has(x):
            u, v = num, den
            du, dv = d(u), d(v)
            raw = mk.frac(mk.row(_wrap(du, dec), _dot, _wrap(v, dec), " \u2212 ", _wrap(u, dec), _dot, _wrap(dv, dec)),
                          mk.sup(show(v, dec) if v.is_Symbol else mk.paren(show(v, dec)), "2"))
            r = (du * v - u * dv) / v ** 2
            steps.append(("Quotient rule: (u′v − uv′) ÷ v²", mk.row(ddx(e, x, dec), EQ, raw), (e, r)))
            return r
        if e.is_Mul:
            fs = sorted(sp.Mul.make_args(e), key=lambda f: (0 if f.is_Pow and f.base == x or f == x else 1, str(f)))
            u, v = fs[0], sp.Mul(*fs[1:])
            du, dv = d(u), d(v)
            raw = mk.row(_wrap(du, dec), _dot, _wrap(v, dec), " + ", _wrap(u, dec), _dot, _wrap(dv, dec))
            r = du * v + u * dv
            steps.append(("Product rule: u′v + uv′", mk.row(ddx(e, x, dec), EQ, raw), (e, r)))
            return r
        if e.is_Pow or isinstance(e, sp.exp):
            b, n = e.as_base_exp()
            if not n.has(x):
                if b == x:
                    return say(f"Power rule: bring the {mk.to_text(show(n, dec))} down, then take 1 off the power", e, n * x ** (n - 1))
                db = d(b)
                return say("Chain rule with the power rule: power down, one less, times the derivative of the inside",
                           e, n * b ** (n - 1) * db)
            if not b.has(x):
                k = sp.log(b)
                if n == x:
                    return say("ℯ to the x is its own derivative" if b == sp.E else
                               "An exponential keeps itself, times ln of its base", e, e * k)
                dn = d(n)
                return say("Chain rule: the exponential keeps itself, times the derivative of its power", e, e * k * dn)
            k = n * sp.log(b)                                    # x^x
            dk = d(k)
            return say("Write it as ℯ to the (power × ln base), then use the chain rule", e, e * dk)
        if e.func in _TABLE:
            name, f = _TABLE[e.func]
            u = e.args[0]
            if u == x:
                return say(f"Known derivative of {name}", e, f(x))
            du = d(u)
            return say(f"Chain rule: derivative of {name}, times the derivative of the inside", e, f(u) * du)
        raise NoSteps
    r = d(e)
    if not steps:
        note = "A constant never changes, so its derivative is 0" if r == 0 else f"The derivative of {x.name} is 1"
        steps.append((note, mk.row(ddx(e, x, dec), EQ, show(r, dec)), (e, r)))
    # the shortest form, but factoring has to earn its place: 2x sin(x) + x² cos(x) is easier to follow
    tidy = min(((r, 0), (sp.expand_mul(r), 0), (sp.simplify(r), 2), (sp.factor(r), 2)),
               key=lambda v: (sp.count_ops(v[0]) + v[1], len(str(v[0]))))[0]
    if show(tidy, dec) != show(steps[-1][2][1], dec) or "rule: " in steps[-1][0] and steps[-1][0][0] in "PQ":
        if mk.row(ddx(e, x, dec), EQ, show(tidy, dec)) != steps[-1][1]:
            steps.append(("Tidy up", mk.row(ddx(e, x, dec), EQ, show(tidy, dec)), (e, tidy)))
    return steps, tidy


_dot = " \u00b7 "


def _wrap(e, dec):
    m = show(e, dec)
    return mk.paren(m) if e.is_Add or e.could_extract_minus_sign() else m


def _int(e, x, dec):
    m = show(e, dec)
    return mk.row("\u222b", mk.paren(m) if e.is_Add else m, f"\u2009d{x.name}")


def integral(e, x, dec):
    from sympy.integrals import manualintegrate as mi

    steps, used = [], []

    def say(note, e, v, r):
        steps.append((note, mk.row(_int(e, v, dec), EQ, show(r, dec)), (e, v, r)))

    def go(rule):
        if len(steps) > 40:
            raise NoSteps
        n, v = type(rule).__name__, rule.variable
        f = rule.integrand
        if n == "AlternativeRule":
            best, mark = None, len(steps)              # several ways: show the shortest that works
            for alt in rule.alternatives[:4]:
                try:
                    r = go(alt)
                    if best is None or len(steps) - mark < len(best[1]):
                        best = (r, steps[mark:])
                except NoSteps:
                    pass
                del steps[mark:]
            if best is None:
                raise NoSteps
            steps.extend(best[1])
            return best[0]
        r = rule.eval()
        if n == "ConstantRule":
            say("A constant integrates to itself times the variable", f, v, r)
        elif n == "PowerRule":
            say("Power rule: add 1 to the power, divide by the new power", f, v, r)
        elif n in ("ReciprocalRule", "NestedPowRule") and f in (1 / v,):
            r = sp.log(sp.Abs(v))
            say("The integral of 1 over the variable is ln of its size", f, v, r)
        elif n == "ConstantTimesRule":
            inner = go(rule.substep)
            r = sp.expand_mul(rule.constant * inner)
            say(f"Constant multiple: the {mk.to_text(show(rule.constant, dec))} waits outside", f, v, r)
        elif n == "AddRule":
            r = sp.Add(*[go(s) for s in rule.substeps])
            say("Sum rule: integrate term by term, then add", f, v, r)
        elif n == "URule":
            u = next(s for s in (sp.Symbol(k, real=True) for k in "uwstz") if s != x and s not in used)
            used.append(u)
            sub = rule.substep
            steps.append((f"Substitute {u.name} = {mk.to_text(show(rule.u_func, dec))}, so d{u.name} = "
                          f"{mk.to_text(_wrap(sp.diff(rule.u_func, v), dec))} d{v.name}",
                          mk.row(_int(f, v, dec), EQ, _int(sub.integrand.subs(rule.u_var, u), u, dec)), None))
            inner = go(_rename(sub, rule.u_var, u))
            used.pop()
            r = inner.subs(u, rule.u_func)
            say(f"Put {mk.to_text(show(rule.u_func, dec))} back in place of {u.name}", f, v, r)
        elif n == "PartsRule":
            if rule.second_step is None:
                raise NoSteps
            vfun = rule.v_step.eval()
            du = sp.diff(rule.u, v)
            steps.append((f"By parts, ∫u dv = uv − ∫v du, with u = {mk.to_text(show(rule.u, dec))} and "
                          f"dv = {mk.to_text(show(rule.dv, dec))} d{v.name}",
                          mk.row(_int(f, v, dec), EQ, _wrap(rule.u, dec), _dot, _wrap(vfun, dec), " \u2212 ",
                                 _int(sp.expand_mul(vfun * du), v, dec)), None))
            second = go(rule.second_step)
            r = rule.u * vfun - second
            say("Put the pieces together", f, v, r)
        elif n == "RewriteRule":
            steps.append(("Rewrite it in a form that can be integrated",
                          mk.row(_int(f, v, dec), EQ, _int(rule.rewritten, v, dec)), None))
            return go(rule.substep)
        elif n in ("SinRule", "CosRule", "ExpRule", "SecTanRule", "CscCotRule", "Sec2Rule", "Csc2Rule", "ArctanRule",
                   "ArcsinRule", "SinhRule", "CoshRule"):
            say("Known integral", f, v, r)
        else:
            raise NoSteps
        return r
    r = go(mi.integral_steps(e, x))
    return steps, r


def _rename(rule, old, new):
    """The same rule tree with SymPy's private _u written as a plain u."""
    from dataclasses import fields, is_dataclass, replace

    if isinstance(rule, list):
        return [_rename(r, old, new) for r in rule]
    if is_dataclass(rule):
        return replace(rule, **{f.name: _rename(getattr(rule, f.name), old, new) for f in fields(rule)})
    if isinstance(rule, sp.Basic):
        return rule.subs(old, new)
    return rule
