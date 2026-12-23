# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Which problem is it, who solves it, and is every line true? (D26)"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from fractions import Fraction

from .. import markup as mk
from ..basic import CalcError
from ..formatting import format_number
from ..scientific import evaluate_scientific

LEVEL_STEPS, LEVEL_ANSWER = "steps", "answer"
ABOUT = "\u2248"
TASKS = ("auto", "derivative", "integral")
METHODS = {"roots": "Square roots", "factor": "Factoring", "formula": "Quadratic formula", "square": "Completing the square"}


@dataclass
class Step:
    note: str
    math: object


@dataclass
class Solution:
    problem: str                      # as typed
    read: object                      # how P-Calc read it, as markup
    kind: str                         # "Linear equation"
    level: str = LEVEL_STEPS          # LEVEL_ANSWER: right answer, but no hand-style steps
    steps: list[Step] = field(default_factory=list)
    answer: object = ""
    close: str = ""                   # "x ≈ 1.414" when the exact answer isn't a plain number
    check: list[Step] = field(default_factory=list)
    message: str = ""
    method: str = ""
    methods: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Solution":
        """Checked: this comes from another process, and is about to be drawn."""
        d = dict(d)
        for key in ("steps", "check"):
            d[key] = [Step(str(s["note"]), s["math"]) for s in d[key]]
        sol = cls(**d)
        if not all(mk.valid(m) for m in [sol.read, sol.answer, *[s.math for s in sol.steps + sol.check]]):
            raise ValueError("badly formed maths")
        return sol

    def to_text(self) -> str:
        out = [f"Problem: {mk.to_text(self.read)}", ""]
        if self.level == LEVEL_ANSWER and self.message:
            out += [self.message, ""]
        for i, s in enumerate(self.steps, 1):
            out += [f"{i}. {s.note}", f"   {mk.to_text(s.math)}"]
        out += ["", f"Answer: {mk.to_text(self.answer)}"]
        if self.close:
            out.append(f"        {self.close}")
        if self.level == LEVEL_STEPS and self.message:
            out.append(self.message)
        if self.check:
            out += ["", "Check:"] + [f"   {s.note} {mk.to_text(s.math)}".rstrip() for s in self.check]
        return "\n".join(out)


def solve(text: str, task: str = "auto", method: str = "", degrees: bool = True) -> Solution:
    """Read, solve and check `text`. Raises CalcError, with a plain reason, when it can't."""
    try:
        return _solve(text, task, method, degrees)
    except CalcError:
        raise
    except (RecursionError, ArithmeticError, TypeError, ValueError, AttributeError, NotImplementedError,
            IndexError, KeyError, StopIteration, AssertionError) as err:
        # SymPy raises all of these for problems it can't do. Never an answer nobody checked.
        raise CalcError("P-Calc can't work this one out. It says so rather than guess.") from err


def _solve(text, task, method, degrees) -> Solution:
    if not isinstance(text, str) or not text.strip():
        raise CalcError("Type a problem first, like 2x + 3 = 11.")
    if task not in TASKS:
        raise CalcError("That is not something P-Calc can do.")
    if len(text) > 800:
        raise CalcError("Too long for worked steps.")
    body = text.strip().rstrip("?").strip()
    m = re.match(r"(?i)^(?:d/d([a-z])\s*|deriv(?:ative|e)?(?: of)?\s+|differentiate\s+)(.*)$", body, re.S)
    if m:
        task, body = "derivative", m.group(2)
        letter = m.group(1) or ""
    else:
        letter = ""
        m = re.match(r"(?i)^(?:\u222b\s*|integra(?:l|te)(?: of)?\s+)(.*)$", body, re.S)
        if m:
            task, body = "integral", m.group(1)
    body = re.sub(r"(?i)^(solve|find|work out|calculate|simplify)\s*:?\s+", "", body)
    if task == "derivative":
        return _derivative(text, body, letter)
    if task == "integral":
        return _integral(text, body)
    parts = [p for p in re.split(r"[;\n]|,(?!\d{3}(?!\d))|\band\b", body) if p.strip()]
    if len(parts) == 2 and all(p.count("=") == 1 for p in parts):
        return _system(text, parts)
    if len(parts) > 1:
        raise CalcError("P-Calc solves one equation, or two with two unknowns. Separate them with ;")
    if body.count("=") > 1:
        raise CalcError("There is more than one = sign.")
    if "=" in body:
        left, right = body.split("=")
        if not right.strip():                       # "2 + 3 =" is just a sum
            return _expression(text, left, degrees)
        return _equation(text, left, right, method)
    return _expression(text, body, degrees)


# ------------------------------------------------------------------ helpers
def _shown(m) -> str:
    return mk.to_text(m)


def _approx(v) -> str:
    """16 good digits of a SymPy number, from 50."""
    import sympy as sp

    n = sp.N(v, 50)
    if not n.is_Float:
        n = sp.Float(n, 50)
    r = Fraction(sp.Rational(n).p, sp.Rational(n).q)
    from ..formatting import _render, _round_to

    if r == 0:
        return "0"
    man, exp = _round_to(r, 10)
    return _render(Fraction(man) * Fraction(10) ** exp * (1 if r > 0 else -1), False, "\u2212")


def _zero(e) -> bool:
    """Is this exactly zero? Symbolic first, then 60 digits: both must be willing to say yes."""
    import sympy as sp

    e = sp.sympify(e)
    if e == 0:
        return True
    if e.free_symbols:
        s = sp.simplify(e)
        if s == 0:
            return True
        ok = 0
        for k in (sp.Rational(7, 10), sp.Rational(23, 17), sp.Rational(-31, 40), sp.Rational(5, 2)):
            v = sp.N(e.subs({x: k + i * sp.Rational(1, 7) for i, x in enumerate(sorted(e.free_symbols, key=str))}), 60)
            if not v.is_number or v.has(sp.nan, sp.zoo, sp.oo):
                continue
            if abs(v) > sp.Float("1e-40"):
                return False
            ok += 1
        return ok >= 2
    return abs(sp.N(e, 60, maxn=400)) < sp.Float("1e-45")


def _answer_only(sol: Solution, why: str) -> Solution:
    sol.level, sol.steps, sol.message = LEVEL_ANSWER, [], why
    return sol


# ------------------------------------------------------------------ sums
def _expression(text, body, degrees) -> Solution:
    from . import arithmetic
    from .reader import has_decimal, letters, read, write

    tree = read(body)
    if letters(tree):
        return _simplify(text, tree)
    dec = has_decimal(tree)
    want = arithmetic.value(tree, degrees)
    shown = evaluate_scientific(body, degrees=degrees)          # what the main display says
    if shown.value != want if shown.exact else abs(shown.value - want) > max(1, abs(want)) / 10 ** 30:
        raise CalcError("P-Calc read this in two different ways, so it isn't showing steps. Add brackets to say which you mean.")
    try:
        first, lines, _, exact = arithmetic.work(tree, degrees, dec)
    except AssertionError:
        first, lines, exact = write(tree), None, True
    from .reader import number

    sol = Solution(text, first, "Arithmetic")
    final = lines[-1][1] if lines else first
    sol.answer = final if lines is not None else number(Fraction(want))
    if isinstance(sol.answer, list):
        sol.close = f"\u2248 {format_number(want)}" if len(format_number(want)) > 12 else f"= {format_number(want)}"
    if lines is None:
        return _answer_only(sol, "Right answer, but the steps could not be proved, so they are not shown.")
    sol.steps = [Step(n, m) for n, m in lines]
    if not exact:
        sol.message = "\u2248 means worked to 50 digits and shown rounded: there is no exact decimal."
    if not lines:
        sol.message = "Nothing to work out: it is already a number."
    return sol


def _simplify(text, tree) -> Solution:
    import sympy as sp

    from .reader import has_decimal, write
    from .symbols import show, to_sympy

    e, dec = to_sympy(tree), has_decimal(tree)
    sol = Solution(text, write(tree), "Expression")
    best = min((sp.expand(e), sp.simplify(e)), key=sp.count_ops)
    if not _zero(best - e):
        best = e
    sol.answer = show(best, dec)
    f = sp.factor(e)
    if f != best and _zero(f - e) and f.is_Mul | f.is_Pow:
        sol.check = [Step("Factored:", show(f, dec))]
    return _answer_only(sol, "There is no = sign, so there is nothing to solve. This is the expression simplified; "
                             "pick Derivative or Integral for calculus.")


# ------------------------------------------------------------------ equations
def _equation(text, left, right, method) -> Solution:
    import sympy as sp

    from . import algebra
    from .reader import has_decimal, letters, read, write
    from .symbols import symbol, to_sympy

    try:
        lt = read(left)
        rt = read(right)
    except CalcError as err:
        raise CalcError(err.message) from None
    names = sorted(letters(lt) | letters(rt))
    dec = has_decimal(lt) or has_decimal(rt)
    given = mk.row(write(lt), " = ", write(rt))
    L, R = to_sympy(lt), to_sympy(rt)
    if not names:
        same = _zero(L - R)
        sol = Solution(text, given, "Statement", answer="True" if same else "False")
        return _answer_only(sol, "There is no unknown here, so this is either true or not.")
    if len(names) > 1:
        raise CalcError(f"There are {len(names)} unknowns ({', '.join(names)}) and one equation. Add a second one after a ;")
    x = symbol(names[0])
    try:
        p = sp.Poly(sp.expand(L - R), x)
        rational = all(c.is_Rational for c in p.all_coeffs())
        plain = sp.expand(L).is_polynomial(x) and sp.expand(R).is_polynomial(x) and not _divides_by(lt, x) and not _divides_by(rt, x)
    except (sp.PolynomialError, sp.polys.polyerrors.CoercionFailed):
        p, rational, plain = None, False, False
    degree = p.degree() if p is not None and rational and plain else -1
    sol = Solution(text, given, {1: "Linear equation", 2: "Quadratic equation"}.get(degree, "Equation"))
    if degree in (0, 1) or degree == -sp.oo or plain and rational and p.is_zero:
        sol.kind = "Linear equation"
        lines, roots = algebra.linear(L, R, x, dec, given)
        if roots in ("all", "none"):
            sol.steps = [Step(n, m) for n, m, _ in lines]
            sol.answer = "Every number works" if roots == "all" else "No number works"
            sol.message = ("Both sides are always equal." if roots == "all" else "The two sides can never be equal.")
            if not _lines_hold(lines, x, [sp.Integer(0), sp.Integer(1)], sp.Eq(L, R, evaluate=False)):
                return _answer_only(sol, sol.message)
            return sol
        return _finish(sol, lines, roots, L, R, x, dec)
    if degree == 2:
        lines, roots, used, can, disc = algebra.quadratic(L, R, x, dec, given, method)
        sol.method, sol.methods = used, can
        if disc < 0:
            sol.steps = [Step(n, m) for n, m, _ in lines]
            sol.answer = "No real number works"
            sol.message = "It would need the square root of a negative number."
            comp = [sp.simplify(r) for r in sp.roots(p, x)]
            if len(comp) == 2 and all(_zero((L - R).subs(x, r)) for r in comp):
                from .symbols import show

                sol.check = [Step("With complex numbers:", mk.row(x.name, " = ", show(comp[0], dec), " or ", x.name, " = ", show(comp[1], dec)))]
            return sol
        return _finish(sol, lines, roots, L, R, x, dec)
    return _other(sol, L, R, x, dec, p if rational and plain else None)


def _divides_by(t, x) -> bool:
    from .reader import Bin, letters

    if isinstance(t, Bin) and t.op == "/" and letters(t.b):
        return True
    return any(_divides_by(getattr(t, k), x) for k in ("a", "b") if getattr(t, k, None) is not None)


def _lines_hold(lines, x, tries, original) -> bool:
    """Each line that is an equation must be true for exactly the values the original is true for."""
    for _, _, eq in lines:
        if eq is None:
            continue
        for v in tries:
            if _zero((eq.lhs - eq.rhs).subs(x, v)) != _zero((original.lhs - original.rhs).subs(x, v)):
                return False
    return True


def _finish(sol, lines, roots, L, R, x, dec) -> Solution:
    import sympy as sp

    from .algebra import _answers
    from .symbols import show

    original = sp.Eq(L, R, evaluate=False)
    if not all(_zero((L - R).subs(x, r)) for r in roots):
        raise CalcError("P-Calc could not prove its own answer to this one, so it isn't showing it.")
    sol.answer = _answers(x, roots, dec)
    if any(not r.is_Rational for r in roots):
        sol.close = " or ".join(f"{x.name} \u2248 {_approx(r)}" for r in roots)
    elif not dec and any(r.q != 1 for r in roots):
        sol.close = " or ".join(f"{x.name} = {format_number(Fraction(int(r.p), int(r.q)))}" if _ends(r) else
                                f"{x.name} {ABOUT} {_approx(r)}" for r in roots)
    # the answers and three values that are not answers must agree with every line
    others = [v for v in (sp.Integer(1), sp.Integer(-2), sp.Rational(7, 3), sp.Integer(5)) if v not in roots][:3]
    if _lines_hold(lines, x, list(roots) + others, original):
        sol.steps = [Step(n, m) for n, m, _ in lines]
    else:
        _answer_only(sol, "Right answer, but one of the steps could not be proved, so they are not shown.")
    for r in roots:
        a, b = sp.radsimp(sp.expand(L.subs(x, r))), sp.radsimp(sp.expand(R.subs(x, r)))
        if a != b:
            a, b = sp.simplify(a), sp.simplify(b)
        note = f"{x.name} = {mk.to_text(show(r, dec))}:"
        sol.check.append(Step(note, mk.row("left ", show(a, dec), ", right ", show(b if a != b else a, dec), " \u2713")))
    return sol


def _ends(r) -> bool:
    from ..formatting import is_exact_decimal

    return is_exact_decimal(Fraction(int(r.p), int(r.q)))


def _other(sol, L, R, x, dec, poly) -> Solution:
    """No hand method here: find the answers, prove each one, and say what is and isn't known."""
    import sympy as sp

    from .symbols import show

    roots, sure, repeats = [], False, ""
    if poly is not None:
        sol.kind = f"Polynomial equation of degree {poly.degree()}"
        found = poly.real_roots(multiple=False)
        exact = [r for r, _ in found]
        simple = [sp.radsimp(sp.sqrtdenest(r.rewrite(sp.sqrt))) if not r.has(sp.CRootOf) else r for r in exact]
        roots, sure = simple, True
    else:
        z = sp.solveset(L - R, x, sp.S.Reals)
        if z is sp.S.EmptySet:
            roots, sure = [], True
        elif isinstance(z, sp.FiniteSet):
            roots, sure = list(z), True
        elif isinstance(z, (sp.Interval, sp.Union)) or z.has(sp.ImageSet):
            some = sorted({r for r in z.intersect(sp.Interval(-10, 10))} if z.intersect(sp.Interval(-10, 10)).is_FiniteSet
                          else set(), key=lambda r: sp.N(r))
            roots = some
            repeats = f" It repeats for ever: these are the ones between {x.name} = \u221210 and {x.name} = 10."
            if not some:
                raise CalcError("This one has endless answers that P-Calc can't write as a list yet.")
        else:
            try:
                roots = [r for r in sp.solve(L - R, x) if r.is_real]
            except NotImplementedError:
                roots = []
            if not roots:
                raise CalcError("P-Calc can't solve this kind of equation. It says so rather than guess.")
    good = []
    for r in roots:
        if r.has(sp.LambertW) or r.has(sp.CRootOf):
            ok = abs(sp.N((L - R).subs(x, sp.N(r, 60)), 40)) < sp.Float("1e-30")
        else:
            ok = _zero((L - R).subs(x, r))
        if ok:
            good.append(r)
    if len(good) != len(roots):
        sure = False
        if not good:
            raise CalcError("P-Calc could not prove an answer to this one, so it isn't showing one.")
    good.sort(key=lambda r: sp.N(r, 30))
    if not good:
        sol.answer = "No real number works"
        return _answer_only(sol, "No hand-style steps for this kind of equation yet.")
    parts, closes = [], []
    for r in good:
        try:
            m = show(r, dec)
            if len(mk.to_text(m)) > 60:
                raise CalcError("long")
            parts.append(mk.row(x.name, " = ", m))
            if not r.is_Rational:
                closes.append(f"{x.name} \u2248 {_approx(r)}")
        except CalcError:
            parts.append(f"{x.name} \u2248 {_approx(r)}")
    joined = []
    for p_ in parts:
        joined += [" or " if joined else "", p_]
    sol.answer, sol.close = mk.row(*joined), " or ".join(closes)
    sol.check = [Step("Each answer was put back into the equation and fits.", "")]
    return _answer_only(sol, "No hand-style steps for this kind of equation yet, only the answer, checked." +
                        ("" if sure else repeats or " There may be more answers than these.") +
                        (" Angles are in radians." if (L - R).has(sp.sin, sp.cos, sp.tan, sp.asin, sp.acos, sp.atan) else ""))


def _system(text, parts) -> Solution:
    import sympy as sp

    from . import algebra
    from .reader import has_decimal, letters, read, write
    from .symbols import symbol, to_sympy

    eqs, reads, names, dec = [], [], set(), False
    for p in parts:
        a, b = (read(s) for s in p.split("="))
        names |= letters(a) | letters(b)
        dec = dec or has_decimal(a) or has_decimal(b)
        eqs.append((to_sympy(a), to_sympy(b)))
        reads.append(mk.row(write(a), " = ", write(b)))
    if len(names) != 2:
        raise CalcError(f"Two equations need two unknowns; these have {len(names)}.")
    xs = [symbol(n) for n in sorted(names)]
    sol = Solution(text, mk.row(reads[0], "   and   ", reads[1]), "Two equations, two unknowns")
    for L, R in eqs:
        try:
            p = sp.Poly(sp.expand(L - R), *xs)
            ok = p.total_degree() <= 1 and all(c.is_Rational for c in p.coeffs())
        except sp.PolynomialError:
            ok = False
        if not ok:
            raise CalcError("P-Calc solves two equations together only when both are straight lines (no x², no xy).")
    lines, ans = algebra.system(eqs, xs, dec)
    sol.steps = [Step(n, m) for n, m, _ in lines]
    if ans == "all":
        sol.answer, sol.message = "Endless answers", "The two equations say the same thing."
        return sol
    if ans == "none":
        sol.answer, sol.message = "No answer", "The two equations contradict each other: the lines never meet."
        return sol
    vals = dict(zip(xs, ans, strict=True))
    if not all(_zero((L - R).subs(vals)) for L, R in eqs):
        raise CalcError("P-Calc could not prove its own answer to this one, so it isn't showing it.")
    from .symbols import show

    if not all(_zero((e.lhs - e.rhs).subs(vals)) for _, _, e in lines if e is not None):
        _answer_only(sol, "Right answer, but one of the steps could not be proved, so they are not shown.")
    sol.answer = mk.row(xs[0].name, " = ", show(ans[0], dec), ", ", xs[1].name, " = ", show(ans[1], dec))
    for i, (L, R) in enumerate(eqs, 1):
        sol.check.append(Step(f"Equation {i}:", mk.row("left ", show(L.subs(vals), dec), ", right ", show(R.subs(vals), dec), " \u2713")))
    return sol


# ------------------------------------------------------------------ calculus
def _one_letter(tree, letter=""):
    from .reader import letters
    from .symbols import symbol

    names = letters(tree)
    if letter:
        return symbol(letter)
    if len(names) > 1:
        if "x" in names:
            return symbol("x")
        raise CalcError(f"Which letter? There are {len(names)}: {', '.join(sorted(names))}.")
    return symbol(names.pop() if names else "x")


def _derivative(text, body, letter) -> Solution:
    import sympy as sp

    from . import calculus
    from .reader import has_decimal, read, write
    from .symbols import show, to_sympy

    if "=" in body:
        body = re.sub(r"(?i)^\s*(?:y|f\s*\(\s*x\s*\))\s*=", "", body)
    if "=" in body:
        raise CalcError("Type just the expression to differentiate, without an = sign.")
    tree = read(body)
    x, dec = _one_letter(tree, letter.lower()), has_decimal(tree)
    e = to_sympy(tree)
    want = sp.diff(e, x)
    sol = Solution(text, mk.row(mk.frac("d", f"d{x.name}"), mk.paren(write(tree))), "Derivative")
    try:
        lines, ans = calculus.derivative(e, x, dec)
        fine = _zero(ans - want) and all(_zero(sp.diff(a, x) - b) for _, _, (a, b) in lines)
    except (calculus.NoSteps, CalcError):
        lines, ans, fine = [], sp.simplify(want), False
    if not fine:
        ans = sp.simplify(want)
        sol.answer = show(ans, dec)
        return _answer_only(sol, "Right answer, but no hand-style steps for this one yet.")
    sol.steps = [Step(n, m) for n, m, _ in lines]
    sol.answer = show(ans, dec)
    return sol


def _integral(text, body) -> Solution:
    import sympy as sp

    from . import calculus
    from .reader import has_decimal, read, write
    from .symbols import show, to_sympy

    limits = None
    m = re.match(r"(?is)^(.*?)\s+from\s+(.+?)\s+to\s+(.+)$", body)
    if m:
        body, limits = m.group(1), (read(m.group(2)), read(m.group(3)))
    letter = ""
    m = re.match(r"(?s)^(.+?)\s*d([a-z])\s*$", body)
    if m and (m.group(2) in m.group(1) or not re.search("[a-z]", m.group(1))):
        body, letter = m.group(1), m.group(2)
    if "=" in body:
        raise CalcError("Type just the expression to integrate, without an = sign.")
    tree = read(body)
    x, dec = _one_letter(tree, letter), has_decimal(tree)
    e = to_sympy(tree)
    inner = write(tree)
    plain = mk.row("\u222b", mk.paren(inner) if e.is_Add else inner, f"\u2009d{x.name}")
    sol = Solution(text, plain, "Integral")
    try:
        lines, F = calculus.integral(e, x, dec)
        fine = _zero(sp.diff(F, x) - e) and all(_zero(sp.diff(r, v) - f) for _, _, c in lines if c for f, v, r in [c])
    except (calculus.NoSteps, CalcError, NotImplementedError):
        lines, fine, F = [], False, sp.integrate(e, x)
        if F.has(sp.Integral) or not _zero(sp.diff(F, x) - e):
            if limits is None:
                raise CalcError("P-Calc can't integrate this one. It says so rather than guess.") from None
    if limits is None:
        sol.answer = mk.row(show(F, dec), " + C")
        sol.check = [Step("Differentiating the answer gives the problem back \u2713", "")]
        if not fine:
            return _answer_only(sol, "Right answer, but no hand-style steps for this one yet.")
        sol.steps = [Step(n, m) for n, m, _ in lines] + [Step("Add C, because any constant disappears when you differentiate", sol.answer)]
        return sol
    a, b = to_sympy(limits[0]), to_sympy(limits[1])
    if a.free_symbols or b.free_symbols:
        raise CalcError("The limits must be numbers.")
    sol.kind = "Definite integral"
    sol.read = mk.row(plain, "   from ", write(limits[0]), " to ", write(limits[1]))
    want = sp.integrate(e, (x, a, b))
    if want.has(sp.Integral) or not want.is_finite:
        raise CalcError("That area has no finite value, or P-Calc can't find it.")
    sol.answer = show(sp.simplify(want), dec)
    if not want.is_Rational:
        sol.close = f"\u2248 {_approx(want)}"
    gap = _gaps(e, x, a, b)
    if not fine or gap or not _zero(F.subs(x, b) - F.subs(x, a) - want):
        return _answer_only(sol, "Right answer, but no hand-style steps for this one yet.")
    Fa, Fb = F.subs(x, a), F.subs(x, b)
    sol.steps = [Step(n, m) for n, m, _ in lines] + [
        Step(f"Put in the top limit, {x.name} = {mk.to_text(show(b, dec))}", show(sp.simplify(Fb), dec)),
        Step(f"Put in the bottom limit, {x.name} = {mk.to_text(show(a, dec))}", show(sp.simplify(Fa), dec)),
        Step("Top minus bottom", mk.row(show(sp.simplify(Fb), dec), " \u2212 ", calculus._wrap(sp.simplify(Fa), dec), " = ", sol.answer))]
    return sol


def _gaps(e, x, a, b) -> bool:
    import sympy as sp

    try:
        s = sp.singularities(e, x).intersect(sp.Interval(min(a, b), max(a, b)))
        return s is not sp.S.EmptySet
    except (NotImplementedError, TypeError, ValueError):
        return True
