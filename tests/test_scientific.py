# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import math
import random
from fractions import Fraction as F

import pytest

from phosphor_math import CalcError, evaluate, evaluate_scientific, format_number


@pytest.mark.parametrize("text, want", [
    ("2^10", 1024), ("2^3^2", 512), ("-3^2", -9), ("(-3)^2", 9), ("2^-1", F(1, 2)), ("\u221a16", 4), ("\u221a(9/4)", F(3, 2)),
    ("\u221b27", 3), ("cbrt(-8)", -2), ("(-8)^(1/3)", -2), ("8^(2/3)", 4), ("4^0.5", 2), ("sin(30)", F(1, 2)),
    ("cos(60)", F(1, 2)), ("tan(45)", 1), ("sin(180)", 0), ("sin(-30)", F(-1, 2)), ("sin(390)", F(1, 2)),
    ("asin(0.5)", 30), ("sin\u207b\u00b9(1)", 90), ("acos(0)", 90), ("atan(1)", 45), ("log(1000)", 3), ("log(0.001)", -3),
    ("log2(8)", 3), ("ln(1)", 0), ("5!", 120), ("0!", 1), ("3!!", 720), ("|3-10|", 7), ("2|3-5|", 4), ("5\u00b2", 25),
    ("(1+2)\u00b3", 27), ("10%^2", F(1, 100)), ("3sin(30)", F(3, 2)), ("1^99999999", 1), ("2^3!", 64), ("\u221a\u221a16", 2),
])
def test_exact_answers_stay_exact(text, want):
    r = evaluate_scientific(text)
    assert r.exact and r.value == want


@pytest.mark.parametrize("text, digits", [
    ("\u221a2", "1.41421356237309504880168872420969807856967187537694"),
    ("\u03c0", "3.14159265358979323846264338327950288419716939937510"),
    ("\u212f", "2.71828182845904523536028747135266249775724709369995"),
    ("ln(2)", "0.69314718055994530941723212145817656807550013436025"),
    ("sin(1)", None),
])
def test_close_answers_have_fifty_digits(text, digits):
    r = evaluate_scientific(text, degrees=False)
    assert not r.exact
    if digits:
        assert abs(r.value - F(digits)) < F(1, 10 ** 49)


@pytest.mark.parametrize("text", ["\u221a2*\u221a2-2", "\u03c0-\u03c0", "ln(\u212f)-1", "sin(\u03c0)", "\u221a3^2-3"])
def test_rounding_dust_is_zero(text):
    assert format_number(evaluate_scientific(text, degrees=False).value) == "0"


@pytest.mark.parametrize("text, part", [
    ("tan(90)", "no value"), ("\u221a(0-4)", "no real"), ("ln(0)", "above zero"), ("asin(2)", "never goes above"),
    ("2.5!", "whole numbers"), ("1001!", "go up to"), ("0^0", "no agreed"), ("0^-1", "divide by zero"), ("9^9^9", "too large"),
    ("sin 30", "brackets"), ("foo(2)", "not a function"), ("2e", "power of ten"), ("|3", "partner"), ("2 3", "sign is missing"),
    ("(-1)^0.5", "not a real"), ("__import__('os')", "does not belong"),
])
def test_what_has_no_answer_says_why(text, part):
    with pytest.raises(CalcError) as err:
        evaluate_scientific(text)
    assert part in err.value.message


def test_agrees_with_the_c_library():
    rnd = random.Random(1)
    fns = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "ln": math.log, "log": math.log10, "atan": math.atan,
           "asin": math.asin, "acos": math.acos, "exp": math.exp, "sqrt": math.sqrt}
    for _ in range(600):
        n = rnd.choice(list(fns))
        x = round(rnd.uniform(0.01, 0.99 if n in ("asin", "acos") else 20), 4)
        got = float(evaluate_scientific(f"{n}({x})", degrees=False).value)
        assert math.isclose(got, fns[n](x), rel_tol=1e-11, abs_tol=1e-13), (n, x)


def test_basic_sums_give_the_same_answer_with_the_panel_open():
    """The window always uses the scientific reader, so it must never disagree with the basic one."""
    rnd, same = random.Random(2), 0
    for _ in range(8000):
        text = "".join(rnd.choice("0123456789.,+-*/()% x") for _ in range(rnd.randint(1, 12)))
        try:
            want = evaluate(text)
        except CalcError:
            with pytest.raises(CalcError):
                evaluate_scientific(text)
            continue
        got = evaluate_scientific(text)
        assert got.exact and got.value == want, text
        same += 1
    assert same > 500


def test_nothing_typed_can_crash_it():
    rnd = random.Random(3)
    bits = ["1", "2", "30", ".5", "+", "-", "*", "/", "^", "(", ")", "\u221a", "sin(", "ln(", "!", "%", "\u03c0", "\u212f", "|",
            "\u00b2", "log(", "9", "tan(", "asin(", "^(", "e", ",", "99"]
    for _ in range(15000):
        text = "".join(rnd.choice(bits) for _ in range(rnd.randint(1, 10)))
        try:
            format_number(evaluate_scientific(text, degrees=rnd.random() < 0.5).value)
        except CalcError:
            pass
    for text in ("\u221a" * 1900 + "2", "(" * 1900, "-" * 1900 + "2", "2^" * 900 + "2", "|" * 1900):
        try:
            evaluate_scientific(text)
        except CalcError:
            pass


def test_daily_compound_interest():
    r = evaluate_scientific("1000*(1+0.05/365)^3650")
    assert format_number(r.value, True).startswith("1,648.66")
