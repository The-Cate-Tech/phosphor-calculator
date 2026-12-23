# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Worked solutions: right answers, true steps, and honesty when there are none."""

import random
import time
from fractions import Fraction as F

import pytest

from phosphor_math import CalcError, markup
from phosphor_math.steps import solve
from phosphor_math.steps import core


def answer(problem, **kw):
    return markup.to_text(solve(problem, **kw).answer)


@pytest.mark.parametrize("problem, want", [
    ("2(3+4)-5^2", "\u221211"), ("1/2+1/3", "5/6"), ("2/3*3/4", "1/2"), ("19.99 + 8.5%", "21.68915"), ("100/(1/3)", "300"),
    ("2x+3=11", "x = 4"), ("3(x-2)=5x+4", "x = \u22125"), ("x/3+1/2=2", "x = 9/2"), ("0.5x+1.2=3.7", "x = 5"),
    ("2x+1=2x+3", "No number works"), ("x=x", "Every number works"), ("11=2x+3", "x = 4"),
    ("x^2-5x+6=0", "x = 2 or x = 3"), ("2x^2+7x+3=0", "x = \u22123 or x = \u22121/2"), ("x\u00b2=9", "x = \u22123 or x = 3"),
    ("x^2+4x-1=0", "x = \u22122 \u2212 \u221a5 or x = \u22122 + \u221a5"), ("4x^2-4x+1=0", "x = 1/2"), ("2x^2=8x", "x = 0 or x = 4"),
    ("x^2+x+1=0", "No real number works"), ("2x+3y=12; x-y=1", "x = 3, y = 2"), ("3x-2y=4 and y=1", "x = 2, y = 1"),
    ("x+y=2, 2x+2y=5", "No answer"), ("x+y=2; 2x+2y=4", "Endless answers"),
])
def test_answers_with_steps(problem, want):
    sol = solve(problem)
    assert markup.to_text(sol.answer) == want
    assert sol.level == "steps" and (sol.steps or "=" in problem)


@pytest.mark.parametrize("problem, want", [
    ("3x^4-2x+7", "12x^3 \u2212 2"), ("(3x+1)^5", "15(3x + 1)^4"), ("\u221a(x)", "1/(2\u221ax)"), ("5", "0"), ("ln(x)", "1/x"),
])
def test_derivatives(problem, want):
    sol = solve(problem, task="derivative")
    assert sol.level == "steps" and markup.to_text(sol.answer) == want


@pytest.mark.parametrize("problem, want", [
    ("3x^2+2x+1", "x^3 + x^2 + x + C"), ("1/x", "ln(|x|) + C"), ("integrate x^2 from 0 to 3", "9"),
    ("\u222bsin(x) dx from 0 to \u03c0", "2"), ("integrate 1/x from 1 to e", "1"),
])
def test_integrals(problem, want):
    sol = solve(problem, task="integral")
    assert sol.level == "steps" and markup.to_text(sol.answer) == want


@pytest.mark.parametrize("problem, want", [
    ("x^3-6x^2+11x-6=0", "x = 1 or x = 2 or x = 3"), ("2^x=8", "x = 3"), ("1/x=4", "x = 1/4"), ("|x|=3", "x = \u22123 or x = 3"),
    ("(x^2-1)/(x-1)=0", "x = \u22121"), ("\u221a(x)=x-2", "x = 4"), ("5=6", "False"),
])
def test_no_hand_steps_says_so(problem, want):
    sol = solve(problem)
    assert sol.level == "answer" and not sol.steps and sol.message
    assert markup.to_text(sol.answer) == want


@pytest.mark.parametrize("problem", [
    "", "hello world", "x+y=3", "x^2>4", "2x+=3", "integrate 1/x from -1 to 1", "x=1=2", "1/0", "x+y+z=1; x=2", "(((", "sin x",
    "__import__('os').system('id')", "\u222be^(x^2) dx",
])
def test_refuses_with_a_reason(problem):
    with pytest.raises(CalcError) as err:
        solve(problem)
    assert len(err.value.message) > 10


def test_each_quadratic_method_gives_the_same_answers():
    for m in ("factor", "formula", "square"):
        sol = solve("2x^2-3x-2=0", method=m)
        assert sol.method == m and markup.to_text(sol.answer) == "x = \u22121/2 or x = 2" and len(sol.steps) >= 3


def test_no_x_term_takes_square_roots():
    """Nobody writes the quadratic formula out with b = 0 (seen while testing 0.2.0)."""
    for problem, want, lines in (("x^2=2", "x = \u2212\u221a2 or x = \u221a2", 2), ("4x^2-9=0", "x = \u22123/2 or x = 3/2", 4),
                                 ("16=x^2", "x = \u22124 or x = 4", 3), ("5-x^2=1", "x = \u22122 or x = 2", 4), ("-2x^2=-6", "x = \u2212\u221a3 or x = \u221a3", 3),
                                 ("0.5x^2=8", "x = \u22124 or x = 4", 3), ("3x^2+1=x^2+7", "x = \u2212\u221a3 or x = \u221a3", 4)):
        sol = solve(problem)
        assert sol.level == "steps" and sol.method == "roots", (problem, sol.message)
        assert markup.to_text(sol.answer) == want and len(sol.steps) == lines, sol.to_text()
    assert solve("x^2=9").methods == ["roots", "factor", "formula"]
    assert markup.to_text(solve("x^2=9", method="factor").answer) == "x = \u22123 or x = 3"
    assert solve("x^2+4=0").answer == "No real number works"
    assert solve("x^2=0").level == "steps"


def test_a_leading_minus_is_written_the_way_people_write_it():
    from phosphor_math.steps.reader import read, write
    for typed, want in (("-2x", "\u22122x"), ("-2(x+1)", "\u22122(x + 1)"), ("3*-2x", "3 \u00d7 (\u22122)x"), ("(-2)^2", "(\u22122)^2"),
                        ("5-2x", "5 \u2212 2x"), ("4+-2x", "4 + (\u22122)x"), ("-2x+3", "\u22122x + 3"), ("-2^2", "\u22122^2")):
        assert markup.to_text(write(read(typed))) == want
    assert len(solve("-2x+3=11").steps) == 2                # no empty "multiply out" step first


def test_random_equations_are_all_solved_right():
    """Made backwards from a known answer, so the test doesn't trust the solver at all."""
    rnd = random.Random(5)
    for _ in range(40):
        x, a, c = F(rnd.randint(-20, 20), rnd.choice([1, 1, 2, 3])), rnd.choice([-7, -3, 2, 4, 9]), rnd.randint(-6, 6)
        if a == c:
            continue
        b = rnd.randint(-15, 15)
        d = a * x + b - c * x
        sol = solve(f"{a}x + {b} = {c}x + {d.numerator}/{d.denominator}")
        assert sol.level == "steps", sol.problem
        got = markup.to_text(sol.answer).replace("\u2212", "-").split(" = ")[1]
        assert F(got) == x, sol.problem
    for _ in range(25):
        p, q, a = rnd.randint(-9, 9), rnd.randint(-9, 9), rnd.choice([-2, -1, 1, 1, 3])
        sol = solve(f"{a}x^2 + {-a * (p + q)}x + {a * p * q} = 0".replace("+ -", "- "))
        got = {F(t.split(" = ")[1]) for t in markup.to_text(sol.answer).replace("\u2212", "-").split(" or ")}
        assert got == {F(p), F(q)} and sol.level == "steps", sol.problem


def test_random_sums_never_show_a_false_step():
    rnd, n = random.Random(6), 0
    from phosphor_math import evaluate
    for _ in range(300):
        text = " ".join(str(rnd.randint(1, 12)) + " " + rnd.choice("+-*/") for _ in range(3)) + " " + str(rnd.randint(1, 9))
        sol = solve(text)
        assert sol.level == "steps", text
        for step in sol.steps:
            line = markup.to_text(step.math).replace("\u2212", "-")
            assert evaluate(line) == evaluate(text), (text, line)
            n += 1
    assert n > 600


def test_steps_and_the_main_display_always_agree():
    """Both readers, the same random sums, percents and minus signs included. They once disagreed on
    \u221225 \u2212 \u221223%: a percent with a minus in front was read as a plain number by one of them."""
    from phosphor_math import evaluate
    rnd, seen = random.Random(9), 0
    fixed = ["-25 - -23% - 7", "100+(10%)", "100+-10%", "50%", "-50%", "100-(-10%)", "200*-10%", "10%%+1", "100+10%+10%"]
    for i in range(700):
        text = fixed[i] if i < len(fixed) else "".join(
            rnd.choice(["", "-", "("]) + str(rnd.randint(1, 40)) + rnd.choice(["", "%", ")", "^2", "%)"]) + rnd.choice("+-*/")
            for _ in range(rnd.randint(1, 4))) + "7"
        try:
            want = evaluate(text) if "^" not in text else None
        except CalcError:
            continue
        try:
            sol = solve(text)
        except CalcError:
            assert "^" in text, text                # the everyday engine worked it out, so this must
            continue
        if want is not None:
            assert evaluate(markup.to_text(sol.answer).replace("\u2212", "-")) == want, text
            seen += 1
    assert seen > 100


def test_a_false_step_is_never_shown(monkeypatch):
    """Sabotage the step maker: the answer must stay right, and the steps must disappear."""
    from phosphor_math.steps import algebra
    import sympy as sp
    real = algebra.linear

    def lying(L, R, x, dec, given):
        steps, roots = real(L, R, x, dec, given)
        steps[0] = (steps[0][0], "2x = 9", sp.Eq(2 * x, 9, evaluate=False))
        return steps, roots
    monkeypatch.setattr(algebra, "linear", lying)
    sol = solve("2x+3=11")
    assert sol.level == "answer" and not sol.steps and markup.to_text(sol.answer) == "x = 4"


def test_a_false_answer_is_never_shown(monkeypatch):
    from phosphor_math.steps import algebra
    import sympy as sp
    monkeypatch.setattr(algebra, "linear", lambda *a: ([], [sp.Integer(5)]))
    with pytest.raises(CalcError):
        solve("2x+3=11")


def test_the_worker_can_be_stopped():
    from phosphor_calculator import solver
    start = time.monotonic()
    old, solver.SECONDS = solver.SECONDS, 3
    try:
        with pytest.raises(CalcError) as err:
            solver.solve_and_wait("integrate 1/(x^7+x+1)")
    finally:
        solver.SECONDS = old
    assert "stopped" in err.value.message and time.monotonic() - start < 8


def test_replies_from_the_worker_are_checked():
    from phosphor_calculator import solver
    for raw in (b"", b"nonsense", b"{}", b'{"ok": true, "solution": {"read": 5}}', b'{"ok": true}', b"[]"):
        with pytest.raises(CalcError):
            solver.read_reply(raw)
    assert not markup.valid(["frac", "1"]) and not markup.valid(["script", "x"]) and not markup.valid(5)


def test_every_output_form_is_made_from_the_same_maths():
    import xml.dom.minidom
    for problem, task in (("2x^2+3x-4=0", "auto"), ("x ln(x)", "integral"), ("sin(x)/x", "derivative"), ("1/2+50%", "auto")):
        sol = solve(problem, task=task)
        assert core.Solution.from_dict(sol.to_dict()) == sol
        for m in [sol.read, sol.answer] + [s.math for s in sol.steps]:
            xml.dom.minidom.parseString(f"<math>{markup.to_mathml(m)}</math>")
            star = markup.to_starmath(m)
            assert star.count("{") == star.count("}")
            tex = markup.to_latex(m)
            assert tex.count("{") == tex.count("}")
