# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The arithmetic. If one of these fails, the calculator is wrong: nothing else matters."""

from fractions import Fraction as F

import pytest

from phosphor_math import CalcError, evaluate, format_number
from phosphor_math import basic


def test_point_one_plus_point_two_is_point_three():
    """The brief's first required test. Binary floats give 0.30000000000000004."""
    assert evaluate("0.1 + 0.2") == F(3, 10)
    assert format_number(evaluate("0.1 + 0.2")) == "0.3"
    assert 0.1 + 0.2 != 0.3   # what this program must never do


@pytest.mark.parametrize("text, want", [
    ("1 + 1", 2), ("7 - 10", -3), ("6 * 7", 42), ("1 / 4", F(1, 4)),
    ("2 + 3 * 4", 14), ("(2 + 3) * 4", 20), ("2 * 3 + 4", 10), ("20 / 4 / 5", 1),
    ("10 - 4 - 3", 3), ("2 - -3", 5), ("--5", 5), ("-(2 + 3)", -5), ("+7", 7),
    ("1 / 3 * 3", 1), ("1 / 3 + 1 / 3 + 1 / 3", 1), ("0.1 * 3", F(3, 10)),
    ("1.10 + 2.20", F(33, 10)), ("0.7 + 0.1", F(8, 10)), ("4.35 * 100", 435),
    ("1 - 0.9", F(1, 10)), ("3 * 1.1", F(33, 10)), ("0.1 + 0.7", F(8, 10)),
    (".5 + .5", 1), ("5. + 1", 6), ("007", 7), ("  12  ", 12),
    ("2(3 + 4)", 14), ("(1 + 2)(3 + 4)", 21), ("2(3)(4)", 24), ("((((7))))", 7),
    ("7 \u00f7 2", F(7, 2)), ("\u22123 \u00d7 \u22122", 6), ("2 \u00b7 3", 6), ("2 x 3", 6), ("2 X 3", 6),
    ("1,000 + 1", 1001), ("1,234,567.5 * 2", 2469135), ("12,345", 12345),
    ("1e3", 1000), ("1.5e+2", 150), ("1E-2", F(1, 100)), ("2e\u22121", F(1, 5)), ("1e3 + 1", 1001),
])
def test_arithmetic(text, want):
    assert evaluate(text) == F(want)


@pytest.mark.parametrize("text, want", [
    ("100 + 10%", 110), ("100 - 10%", 90), ("200 * 10%", 20), ("200 / 10%", 2000),
    ("50%", F(1, 2)), ("10%%", F(1, 1000)), ("(10 + 5)%", F(15, 100)),
    ("100 + 10% + 10%", 121),            # each percent is of the running total, like the key
    ("100 + 10% * 2", F(1002, 10)),      # multiplied first, so it is plain 0.1 (D6)
    ("100 + (10%)", 110), ("80 - 25%", 60), ("19.99 + 8.5%", F(1999, 100) * F(1085, 1000)),
    ("-50%", F(-1, 2)), ("100 + -10%", 90), ("10% + 100", F(1001, 10)), ("2(50%)", 1),
])
def test_percent_is_phone_style(text, want):
    assert evaluate(text) == F(want)


@pytest.mark.parametrize("text, part", [
    ("", "Nothing"), ("   ", "Nothing"), ("1 / 0", "divide by zero"), ("5 / (2 - 2)", "divide by zero"),
    ("(1 + 2", "missing its closing"), ("1 + 2)", "no ( before"), ("()", "empty"),
    ("2 +", "stops too early"), ("* 2", "missing before"), ("2 + * 3", "missing before"),
    ("1..2", "one decimal point"), ("1.2.3", "one decimal point"), (".", "digit beside"),
    ("1,5", "thousands"), ("1,00", "thousands"), ("12,34,567", "thousands"), ("1,0000", "thousands"),
    ("2 + a", "basic mode"), ("sin(1)", "basic mode"), ("0.1 + 0.2 =", "="), ("2 ^ 3", "does not belong"),
    ("1e4500", "too large"), ("1e", "power of ten"), ("1e+", "power of ten"), ("%", "missing before"), ("2 $ 3", "does not belong"),
    (")", "no ( before"), ("__import__('os')", "does not belong"),
])
def test_what_cannot_be_worked_out_says_why(text, part):
    with pytest.raises(CalcError) as err:
        evaluate(text)
    assert part in err.value.message


def test_errors_point_at_the_place():
    with pytest.raises(CalcError) as err:
        evaluate("12 + (3 * 4")
    assert err.value.pos == 5
    with pytest.raises(CalcError) as err:
        evaluate("8 / 0")
    assert err.value.pos == 2


def test_limits_stop_a_pasted_monster():
    with pytest.raises(CalcError):
        evaluate("1" * (basic.MAX_LENGTH + 1))
    with pytest.raises(CalcError):
        evaluate("(" * (basic.MAX_DEPTH + 1) + "1" + ")" * (basic.MAX_DEPTH + 1))
    with pytest.raises(CalcError):
        evaluate("1e99999")
    with pytest.raises(CalcError):
        evaluate("1e9999 * 1e9999")
    assert evaluate("(" * basic.MAX_DEPTH + "1" + ")" * basic.MAX_DEPTH) == 1


def test_no_text_can_run_code():
    """The parser is hand-written; eval, exec and compile are not in the engine at all."""
    import ast
    from pathlib import Path

    for py in Path(basic.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(py.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"eval", "exec", "compile", "__import__"}, py
    for hostile in ("__import__('os').system('true')", "().__class__", "open('/etc/passwd')", "1 if 1 else 2"):
        with pytest.raises(CalcError):
            evaluate(hostile)


def test_the_exact_value_behind_a_rounded_one_is_used():
    third = F(1, 3)
    shown = "0.3333333333333333"
    assert evaluate(f"{shown} * 3") != 1                           # without help, the rounding shows
    assert evaluate(f"{shown} * 3", {shown: third}) == 1           # with it, the sum is exact (D7)
    assert evaluate(f"\u2212{shown} \u00d7 3", {shown: third}) == -1
    assert evaluate("0.33333 * 3", {shown: third}) == F(99999, 100000)   # only the exact text matches


def test_only_fractions_never_floats():
    assert isinstance(evaluate("1 / 3"), F)
    assert isinstance(evaluate("2"), F)
    src = open(basic.__file__).read()
    assert "float(" not in src and "import math" not in src and "Decimal" not in src
