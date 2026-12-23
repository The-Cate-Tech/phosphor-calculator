# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The "Solve with steps" window: a problem goes in, checked working comes out.

The work is done in a separate process (solver.py), so this window never freezes and any
problem can be stopped.
"""

from __future__ import annotations

import os
import re
import shutil

from PySide6.QtCore import QProcess, QProcessEnvironment, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from phosphor_math import CalcError
from phosphor_math.steps.core import METHODS, Solution

from .. import APP_NAME, CREDIT, __version__, solver
from ..odt import write_odt
from .icons import icon
from .solution import SolutionView, save_pdf

EXAMPLES = (
    ("2x + 3 = 11", "auto"), ("x\u00b2 \u2212 5x + 6 = 0", "auto"), ("2x + 3y = 12; x \u2212 y = 1", "auto"),
    ("1/2 + 1/3", "auto"), ("x\u00b2 sin(x)", "derivative"), ("3x\u00b2 + 2x", "integral"),
)
TASKS = (("Solve", "auto"), ("Derivative", "derivative"), ("Integral", "integral"))


class SolveWindow(QWidget):
    def __init__(self, degrees: bool = True):
        super().__init__()
        self.setObjectName("solve")
        self.setWindowTitle(f"Solve with steps \u2013 {APP_NAME}")
        self.degrees = degrees
        self.solution: Solution | None = None
        self._process: QProcess | None = None
        self._limit = QTimer(self, singleShot=True, interval=solver.SECONDS * 1000)
        self._limit.timeout.connect(self._too_long)
        self._asked = ("", "auto")

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 8)
        root.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.input = QLineEdit()
        self.input.setObjectName("problem")
        self.input.setPlaceholderText("Type a problem, like 2x + 3 = 11")
        self.input.setAccessibleName("Problem")
        self.input.setMaxLength(400)
        self.input.setClearButtonEnabled(True)
        self.input.returnPressed.connect(self.go)
        self.task = QComboBox()
        self.task.setAccessibleName("What to do")
        for label, key in TASKS:
            self.task.addItem(label, key)
        self.go_button = QPushButton("Work it out")
        self.go_button.setObjectName("primary")
        self.go_button.clicked.connect(self._go_or_stop)
        top.addWidget(self.input, 1)
        top.addWidget(self.task)
        top.addWidget(self.go_button)
        root.addLayout(top)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_start())
        self.pages.addWidget(self._build_result())
        root.addWidget(self.pages, 1)

        credit = QLabel(f"{APP_NAME} {__version__}  \u00b7  {CREDIT}")
        credit.setObjectName("credit")
        credit.setAlignment(Qt.AlignCenter)
        root.addWidget(credit)
        QShortcut(QKeySequence("Escape"), self, activated=self._escape)
        self.resize(620, 680)
        self.setMinimumSize(420, 420)

    def _build_start(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setSpacing(8)
        col.addStretch(1)
        hint = QLabel("Every step is worked out and checked by the maths engine on this computer.\n"
                      "Here x is the unknown. Use * for times.")
        hint.setObjectName("tapeEmpty")
        hint.setAlignment(Qt.AlignCenter)
        hint.setWordWrap(True)
        col.addWidget(hint)
        col.addSpacing(6)
        for problem, task in EXAMPLES:
            label = problem if task == "auto" else f"{dict((k, n) for n, k in TASKS)[task]} of {problem}"
            b = QPushButton(label)
            b.setObjectName("example")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, p=problem, t=task: self.solve(p, t))
            col.addWidget(b, 0, Qt.AlignHCenter)
        col.addStretch(2)
        return page

    def _build_result(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(8)
        self.message = QLabel("")
        self.message.setObjectName("solveMessage")
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.PlainText)
        col.addWidget(self.message)
        self.methods = QWidget()
        row = QHBoxLayout(self.methods)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Method"))
        self._folder = ""                       # where the last one was saved
        self.method = QComboBox()
        self.method.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.method.setAccessibleName("Method")
        self.method.activated.connect(lambda _i: self._start(*self._asked, self.method.currentData()))
        row.addWidget(self.method)
        row.addStretch(1)
        col.addWidget(self.methods)
        self.area = QScrollArea()
        self.area.setObjectName("sheet")
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view = SolutionView()
        self.area.setWidget(self.view)
        col.addWidget(self.area, 1)
        self.actions = QWidget()
        row = QHBoxLayout(self.actions)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for label, name, slot in (("Copy", "ph.copy", self.copy), ("Save PDF", "ph.file-pdf", self.save_pdf),
                                  ("Save document", "ph.file-text", self.save_odt)):
            b = QPushButton(label)
            b.setIcon(icon(name))
            b.setIconSize(QSize(16, 16))
            b.clicked.connect(slot)
            row.addWidget(b)
            if label == "Save document":
                b.setToolTip("An .odt with real, editable formulas: opens in Phosphor Doc-Docs and LibreOffice")
        self.docs = shutil.which("phosphor-doc-doc")
        if self.docs:                                   # shown only when it's there: no greyed-out clutter
            b = QPushButton("Open in Doc-Docs")
            b.clicked.connect(self.open_in_docs)
            row.addWidget(b)
        row.addStretch(1)
        col.addWidget(self.actions)
        return page

    # ------------------------------------------------------------ working
    def solve(self, problem: str, task: str = "auto") -> None:
        self.input.setText(problem)
        self.task.setCurrentIndex(max(0, self.task.findData(task)))
        self.go()

    def _go_or_stop(self) -> None:
        if self._process:
            self._stop()
            self._fail("Stopped.")
        else:
            self.go()

    def go(self) -> None:
        self._start(self.input.text().strip(), self.task.currentData(), "")

    def _start(self, problem: str, task: str, method: str) -> None:
        self._stop()
        self._asked = (problem, task)
        if not problem:
            self.pages.setCurrentIndex(0)
            self.input.setFocus()
            return
        self.go_button.setText("Stop")
        self.pages.setCurrentIndex(1)
        self.message.setText("Working\u2026")
        self.message.show()
        proc = QProcess(self)
        env = QProcessEnvironment()
        for k, v in solver.environment().items():
            env.insert(k, v)
        proc.setProcessEnvironment(env)
        proc.setWorkingDirectory("/")
        proc.setProcessChannelMode(QProcess.SeparateChannels)
        proc.finished.connect(lambda _code, _status, p=proc: self._finished(p))
        proc.errorOccurred.connect(lambda _e, p=proc: self._finished(p))
        self._process = proc
        program, *args = solver.command()
        proc.start(program, args)
        proc.write(solver.request(problem, task, method, self.degrees))
        proc.closeWriteChannel()
        self._limit.start()

    def _stop(self) -> None:
        self._limit.stop()
        proc, self._process = self._process, None
        self.go_button.setText("Work it out")
        if proc is not None:
            proc.blockSignals(True)
            proc.kill()
            proc.waitForFinished(1000)
            proc.deleteLater()

    def _too_long(self) -> None:
        self._stop()
        self._fail(solver.TOO_LONG)

    def _finished(self, proc: QProcess) -> None:
        if proc is not self._process:
            return
        raw = bytes(proc.readAllStandardOutput())
        self._stop()
        try:
            self._show(solver.read_reply(raw))
        except CalcError as err:
            self._fail(err.message)

    def _fail(self, text: str) -> None:
        self.solution = None
        self.view.show_solution(None)
        self.message.setText(text)
        self.message.show()
        self.methods.hide()
        self.actions.hide()
        self.pages.setCurrentIndex(1)

    def _show(self, sol: Solution) -> None:
        self.solution = sol
        self.message.hide()
        self.view.show_solution(sol)
        self.area.verticalScrollBar().setValue(0)
        self.method.clear()
        for key in sol.methods:
            self.method.addItem(METHODS[key], key)
        self.method.setCurrentIndex(max(0, self.method.findData(sol.method)))
        self.methods.setVisible(len(sol.methods) > 1)
        self.actions.show()

    # ------------------------------------------------------------ taking it away
    def _note(self, text: str) -> None:
        self.message.setText(text)
        self.message.show()

    def copy(self) -> None:
        if self.solution:
            QApplication.clipboard().setText(self.solution.to_text())
            self._note("Copied as text.")

    def _where(self, title: str, suffix: str, kind: str) -> str:
        folders = (self._folder, QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation), os.path.expanduser("~"))
        folder = next((f for f in folders if f and os.path.isdir(f)), "")
        name = re.sub(r"[^A-Za-z0-9]+", " ", self.solution.kind).strip()
        path, _ = QFileDialog.getSaveFileName(self, title, os.path.join(folder, f"{name}{suffix}"), f"{kind} (*{suffix})")
        if path and not path.lower().endswith(suffix):
            path += suffix
            # The dialog asked about the name without the ending, so it could not warn about this one.
            if os.path.exists(path) and QMessageBox.question(
                    self, title, f"{os.path.basename(path)} is already there. Replace it?") != QMessageBox.Yes:
                return ""
        if path:
            self._folder = os.path.dirname(path)
        return path

    def _save(self, path: str, how) -> bool:
        try:
            fine = how(self.solution, path) is not False
        except OSError as err:
            self._note(f"Could not save: {err.strerror or err}")
            return False
        self._note(f"Saved {os.path.basename(path)}" if fine else "Could not save there.")
        return fine

    def save_pdf(self) -> None:
        if self.solution and (path := self._where("Save as PDF", ".pdf", "PDF")):
            self._save(path, save_pdf)

    def save_odt(self) -> None:
        if self.solution and (path := self._where("Save as a document", ".odt", "Document")):
            self._save(path, write_odt)

    def open_in_docs(self) -> None:
        if self.solution and (path := self._where("Save, then open in Doc-Docs", ".odt", "Document")) and \
                self._save(path, write_odt) and not QProcess.startDetached(self.docs, [path]):
            self._note("Saved, but Doc-Docs did not start.")

    # ------------------------------------------------------------ window
    def _escape(self) -> None:
        if self._process:
            self._go_or_stop()
        else:
            self.close()

    def closeEvent(self, event) -> None:
        self._stop()
        super().closeEvent(event)
