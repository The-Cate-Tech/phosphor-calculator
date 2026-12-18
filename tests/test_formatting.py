# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
from fractions import Fraction as F

import pytest

from phosphor_math import as_fraction_text, evaluate, format_number, plain_number, shown_exactly
from phosphor_math.formatting import is_exact_decimal


@pytest.mark.parametrize("value, want", [
    (F(0), "0"), (F(3, 10), "0.3"), (F(1, 8), "0.125"), (F(-5), "\u22125"), (F(1, 3), "0.3333333333333333"),
    (F(2, 3), "0.6666666666666667"), (F(200, 3), "66.66666666666667"), (F(1, 7), "0.1428571428571429"),
    (F(-1, 3), "\u22120.3333333333333333"), (F(10) ** 20, "1" + "0" * 20), (F(10) ** 22, "1e+22"),
    (F(15, 10) * F(10) ** 30, "1.5e+30"), (F(1, 10 ** 8), "0.00000001"), (F(1, 10 ** 12), "1e\u221212"),
    (F(123456789, 1000), "123456.789"), (F(1, 1024), "0.0009765625"),
    (F(99999999999999995, 10 ** 17), "0.99999999999999995"),   # ends, so it is shown in full
    (F(2, 3) * 1000, "666.6666666666667"), (F(999999999999999999, 7), "142857142857142857"),
])
def test_format(value, want):
    assert format_number(value) == want


def test_rounding_carries_into_a_new_digit():
    # 0.99999999999999999 recurring-ish: 17 nines then thirds, rounds up to exactly 1
    value = F(1) - F(1, 3 * 10 ** 20)
    assert format_number(value) == "1"
    assert not shown_exactly(value)


def test_half_even_rounding_is_exact_not_float():
    value = F(1, 3) + F(5, 10 ** 17)      # 0.33333333333333338333...
    assert format_number(value) == "0.3333333333333334"


def test_grouping_and_plain():
    v = F(123456789, 100)
    assert format_number(v, group=True) == "1,234,567.89"
    assert format_number(-v, group=True) == "\u22121,234,567.89"
    assert format_number(F(999), group=True) == "999"
    assert format_number(F(1000), group=True) == "1,000"
    assert plain_number(-v) == "-1234567.89"
    assert plain_number(F(1, 10 ** 12)) == "1e-12"


@pytest.mark.parametrize("value", [F(1, 3), F(-22, 7), F(10) ** 25, F(1, 10 ** 15), F(123456789, 1000),
                                   F(5, 6) * 10 ** 24, F(0), F(-1, 8)])
def test_what_is_shown_can_be_typed_back_in(value):
    for text in (format_number(value), format_number(value, group=True), plain_number(value)):
        back = evaluate(text)
        if shown_exactly(value):
            assert back == value
        else:
            assert abs(back - value) <= abs(value) / 10 ** 15
            key = plain_number(abs(value))
            assert evaluate(text, {key: abs(value)}) == value


def test_fraction_text():
    assert as_fraction_text(F(1, 3)) == "1/3"
    assert as_fraction_text(F(-22, 7)) == "\u221222/7"
    assert as_fraction_text(F(1, 4)) == ""                       # 0.25 already says it all
    assert as_fraction_text(F(7)) == ""
    assert as_fraction_text(F(1, 10 ** 7 + 1)) == ""             # too long to help anyone


def test_is_exact_decimal():
    assert is_exact_decimal(F(1, 8)) and is_exact_decimal(F(3, 250)) and is_exact_decimal(F(5))
    assert not is_exact_decimal(F(1, 3)) and not is_exact_decimal(F(1, 6))
