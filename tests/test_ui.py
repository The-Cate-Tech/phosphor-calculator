# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The window, driven the way a person drives it: keyboard, keypad, tape, memory."""

from fractions import Fraction as F

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest

from phosphor_calculator import store
from phosphor_calculator.ui.entry import DIVIDE, MINUS, TIMES
from phosphor_calculator.ui.window import MainWindow


def tape_texts(win):
    return [(r.line.expr, r.result_button.text()) for r in win.tape_rows]


def test_brief_sum_by_keypad(window):
    for name in ("0", "Decimal point", "1", "Plus", "0", "Decimal point", "2", "Equals"):
        window.keys[name].click()
    assert window.entry.text() == "0.3"
    assert window.above.text() == "0.1 + 0.2 ="
    assert tape_texts(window) == [("0.1 + 0.2", "0.3")]


def test_keyboard_entry_shows_real_signs(window):
    QTest.keyClicks(window.entry, "6*7")
    assert window.entry.text() == f"6{TIMES}7"
    assert window.below.text() == "= 42"
    QTest.keyClick(window.entry, Qt.Key_Return)
    assert window.entry.text() == "42"
    window.clear()
    QTest.keyClicks(window.entry, "8/2-3")
    assert window.entry.text() == f"8{DIVIDE}2{MINUS}3"
    QTest.keyClicks(window.entry, "=")
    assert window.entry.text() == "1"
    window.clear()
    QTest.keyClicks(window.entry, "2x3")
    assert window.entry.text() == f"2{TIMES}3"


def test_letters_are_ignored_and_exponent_allowed(window):
    QTest.keyClicks(window.entry, "abc1e3q")
    assert window.entry.text() == "1e3"
    window.equals()
    assert window.entry.text() == "1,000"


def test_typing_after_a_result(window):
    QTest.keyClicks(window.entry, "2+3")
    QTest.keyClick(window.entry, Qt.Key_Return)
    assert window.entry.fresh and window.entry.text() == "5"
    QTest.keyClicks(window.entry, "7")              # a digit starts a new sum
    assert window.entry.text() == "7" and not window.entry.fresh
    window.clear()
    QTest.keyClicks(window.entry, "2+3")
    window.equals()
    window.press("+")                               # a sign carries on from the result
    window.press("1")
    assert window.entry.text() == "5+1"
    window.equals()
    assert window.entry.text() == "6"
    assert len(window.tape_rows) == 3


def test_bare_number_is_not_added_to_the_tape(window):
    window.entry.type_text("5")
    window.equals()
    window.equals()
    assert window.tape_rows == [] and window.entry.text() == "5"
    window.entry.setText(MINUS + "5")
    window.equals()
    assert window.tape_rows == []


def test_exact_carry_over(window):
    window.entry.type_text("1/3")
    window.equals()
    assert window.entry.text() == "0.3333333333333333"
    assert window.below.text() == "= 1/3 exactly"
    for ch in "*3":
        window.entry.type_text(ch)
    window.equals()
    assert window.entry.text() == "1"               # not 0.9999999999999999
    assert window.below.text() == ""


def test_click_to_reuse(window):
    window.entry.type_text("1/3")
    window.equals()
    window.clear()
    row = window.tape_rows[0]
    row.result_button.click()
    assert window.entry.text() == "0.3333333333333333"
    window.press("+")
    row.result_button.click()
    window.equals()
    assert window.entry.text() == "0.6666666666666667"
    assert window.below.text() == "= 2/3 exactly"
    window.clear()
    row.findChild(type(row.result_button), "tapeExpr").click()
    assert window.entry.text() == f"1 {DIVIDE} 3"


def test_errors_keep_the_sum_and_move_the_cursor(window):
    window.entry.setText("8/0")
    window.equals()
    assert window.entry.text() == "8/0"
    assert window.below.text() == "Cannot divide by zero."
    assert window.below.property("state") == "error"
    assert window.tape_rows == []
    window.entry.setText("2+")
    window.equals()
    assert "stops too early" in window.below.text()
    window.entry.setText("2+3)")
    window.equals()
    assert window.entry.cursorPosition() == 3
    window.entry.type_text("5")                      # typing clears the complaint
    assert window.below.property("state") != "error"


def test_memory(window):
    assert not window.memory_label.isVisible()
    window.entry.type_text("5")
    window.press("@m+")
    assert window.tape.memory == 5 and window.memory_label.isVisibleTo(window)
    window.press("@m+")
    assert window.tape.memory == 10
    window.clear()
    window.entry.type_text("1/4")
    window.press("@m-")
    assert window.tape.memory == F(39, 4)
    window.clear()
    window.entry.type_text("2*")
    window.press("@mr")
    assert window.entry.text() == f"2{TIMES}9.75"
    window.press("@mc")
    assert window.tape.memory is None and not window.memory_label.isVisibleTo(window)
    window.press("@mr")
    assert "empty" in window.below.text()


def test_escape_and_backspace(window):
    window.entry.type_text("12")
    QTest.keyClick(window.entry, Qt.Key_Backspace)
    assert window.entry.text() == "1"
    QTest.keyClick(window.entry, Qt.Key_Escape)
    assert window.entry.text() == "" and window.above.text() == "" and window.below.text() == ""
    window.press("@back")
    assert window.entry.text() == ""


def test_grouping_toggle(window):
    window.entry.type_text("1000*1234.5")
    window.equals()
    assert window.entry.text() == "1,234,500"
    window.act_group.setChecked(False)
    assert window.entry.text() == "1234500"
    assert window.tape_rows[0].result_button.text() == "1234500"
    assert not window.settings["group_digits"]
    window.act_group.setChecked(True)
    assert window.entry.text() == "1,234,500"


def test_paste_is_cleaned(window, app):
    QGuiApplication.clipboard().setText("  3 * 4\n- 2 ")
    window.entry.paste_clean()
    assert window.entry.text() == f"3 {TIMES} 4 {MINUS} 2"
    window.clear()
    QGuiApplication.clipboard().setText("import os; os.system('true')")
    window.entry.paste_clean()
    from phosphor_calculator.ui.entry import _ALLOWED
    assert set(window.entry.text()) <= _ALLOWED      # letters, quotes and ; never get in


def test_copy_result(window, app):
    window.entry.type_text("-1/3*3")
    window.equals()
    window.copy_result()
    assert QGuiApplication.clipboard().text() == "-1"
    window.entry.setText("10000000 * 2")
    window.entry.fresh = False
    window.copy_result()
    assert QGuiApplication.clipboard().text() == "20000000"
    assert window.below.text() == "Copied."


def test_history_persists_and_clears(window, app, own_folders):
    window.entry.type_text("0.1+0.2")
    window.equals()
    window.entry.type_text("*10")          # 0.3 x 10 = 3, chained
    window.equals()
    window.press("@m+")
    window.close()
    assert (own_folders / "data" / "phosphor-calculator" / "history.json").exists()

    second = MainWindow()
    second.show()
    app.processEvents()
    assert tape_texts(second) == [("0.1 + 0.2", "0.3"), (f"0.3 {TIMES} 10", "3")]
    assert second.tape.memory == 3 and second.memory_label.isVisibleTo(second)
    second.clear_history()
    assert second.tape_rows == [] and second.tape_empty.isVisibleTo(second)
    second.close()

    third = MainWindow()
    assert third.tape_rows == [] and third.tape.memory == 3
    third.act_keep.setChecked(False)
    assert not (own_folders / "data" / "phosphor-calculator" / "history.json").exists()
    third.close()
    second.deleteLater(); third.deleteLater()


def test_scientific_state_is_remembered(window, app):
    assert window.settings["scientific_open"] is False
    assert not hasattr(window, "arrow")   # the arrow arrives with the panel in 0.2, never greyed out
    window.settings["scientific_open"] = True
    window.close()
    again = MainWindow()
    assert again.settings["scientific_open"] is True
    again.close(); again.deleteLater()


def test_window_and_about(window, app):
    assert window.windowTitle() == "Phosphor Calculator"
    assert not window.windowIcon().isNull()
    assert not window.entry.hasFrame()
    from phosphor_calculator.ui.window import AboutDialog
    about = AboutDialog(window)
    labels = " ".join(w.text() for w in about.findChildren(type(window.above)))
    assert "No network code" in labels and "Dennis Godowsky" in labels
    about.deleteLater()


def test_tape_scrolls_to_newest(window, app):
    for i in range(12):
        window.entry.setText(f"{i}+1")
        window.entry.fresh = False
        window.equals()
    for _ in range(5):
        app.processEvents()
    bar = window.tape_area.verticalScrollBar()
    assert bar.maximum() > 0 and bar.value() == bar.maximum()


def test_theme_tokens_are_the_suite_tokens():
    """These are fixed suite-wide (the brief). A change here must be made in every app."""
    from phosphor_calculator.ui import theme
    want = dict(PANEL_BG="#0d0f13", PANEL_FACE="#171a21", PANEL_EDGE="#262b35", VIEW_BG="#111318",
                STATUS_BG="#0b0d10", INPUT_BG="#14171d", LABEL="#c4c9d4", DIM="#737b8a",
                DISABLED="#4b515d", ACCENT="#8ab4ff", SELECT_BG="#24314a", HOVER_FG="#ffffff",
                GREEN="#4ade80", AMBER="#f2b25c", RED="#f26b6b")
    for k, v in want.items():
        assert getattr(theme, k) == v, k
