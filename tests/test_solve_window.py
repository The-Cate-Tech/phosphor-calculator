# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The "Solve with steps" window, and what can be taken away from it."""

import time
import zipfile

import pytest

from phosphor_calculator import odt, solver
from phosphor_calculator.ui.solution import save_pdf


@pytest.fixture
def solve(app):
    from phosphor_calculator.ui.solve import SolveWindow
    w = SolveWindow()
    w.show()
    yield w
    w.close()
    w.deleteLater()
    app.processEvents()


def wait(app, w, seconds=15):
    end = time.monotonic() + seconds
    while w._process and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)
    assert w._process is None


def test_solves_and_switches_method(app, solve):
    solve.solve("x^2 - 5x + 6 = 0")
    assert solve.go_button.text() == "Stop"
    wait(app, solve)
    assert solve.solution.kind == "Quadratic equation" and solve.methods.isVisible()
    app.processEvents()
    for i in range(solve.method.count()):            # "Factoring" was cut to "Factorin", seen on GNOME
        assert solve.method.width() >= solve.method.fontMetrics().horizontalAdvance(solve.method.itemText(i)) + 38
    solve.method.setCurrentIndex(solve.method.findData("formula"))
    solve.method.activated.emit(solve.method.currentIndex())
    wait(app, solve)
    assert solve.solution.method == "formula"
    solve.copy()
    assert "Answer: x = 2 or x = 3" in app.clipboard().text()


def test_a_bad_problem_gives_a_reason_and_no_buttons(app, solve):
    solve.solve("x + y = 3")
    wait(app, solve)
    assert "unknowns" in solve.message.text() and not solve.actions.isVisible() and solve.solution is None


def test_stop_works_and_the_window_never_waits(app, solve):
    solve.solve("integrate 1/(x^7+x+1)")
    for _ in range(20):
        app.processEvents()
        time.sleep(0.01)
    start = time.monotonic()
    solve.go_button.click()
    assert time.monotonic() - start < 1.5
    assert solve._process is None and solve.message.text() == "Stopped."
    solve.solve("2x=6")
    wait(app, solve)
    assert solve.solution


def test_opens_with_the_sum_from_the_calculator(app, window):
    window.entry.type_text("1000*2+5")
    window.equals()
    window.open_solver()
    wait(app, window.solve_window)
    assert len(window.solve_window.solution.steps) == 2


def test_pdf_and_document(app, tmp_path):
    sol = solver.solve_and_wait("2x^2 + 3x - 4 = 0")
    assert save_pdf(sol, str(tmp_path / "a.pdf"))
    assert (tmp_path / "a.pdf").read_bytes().startswith(b"%PDF-")
    assert not save_pdf(sol, str(tmp_path / "no" / "such" / "a.pdf"))
    odt.write_odt(sol, str(tmp_path / "a.odt"))
    with zipfile.ZipFile(tmp_path / "a.odt") as z:
        first = z.infolist()[0]
        assert first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED
        assert z.testzip() is None
        import xml.dom.minidom
        for n in z.namelist():
            if n.endswith(".xml"):
                xml.dom.minidom.parseString(z.read(n))
        objects = [n for n in z.namelist() if n.startswith("Object ") and n.endswith("content.xml")]
        assert len(objects) >= 6 and b"StarMath 5.0" in z.read(objects[0])
        assert len([n for n in z.namelist() if n.startswith("ObjectReplacements/")]) == len(objects)


def test_saving_never_replaces_a_file_without_asking(app, solve, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox
    solve.solve("2x=6")
    wait(app, solve)
    asked, starts = [], []
    def dialog(_parent, _title, start, _kind):
        starts.append(start)
        return str(tmp_path / "work"), ""                       # typed without ".pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", dialog)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: asked.append(a[2]) or QMessageBox.No)
    solve.save_pdf()
    assert (tmp_path / "work.pdf").exists() and not asked
    (tmp_path / "work.pdf").write_bytes(b"mine")
    solve.save_pdf()
    assert asked and (tmp_path / "work.pdf").read_bytes() == b"mine"
    assert starts[1].startswith(str(tmp_path))                   # opens where the last one was saved
