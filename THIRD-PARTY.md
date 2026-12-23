# What Phosphor Calculator stands on

Phosphor Calculator's own code is GPL-3.0-or-later. This lists everything it installs or carries,
read from each package's own metadata and licence files, at the versions named. What each package
owes for them is in [docs/LICENSING.md](docs/LICENSING.md). A careful reading, not legal advice.

## Python packages

| package | version | licence, as it declares | used under | source |
|---|---|---|---|---|
| PySide6-Essentials (Qt 6: QtCore, QtGui, QtWidgets, QtSvg) | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | LGPL-3.0-only | https://code.qt.io/cgit/pyside/pyside-setup.git |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | LGPL-3.0-only | https://code.qt.io/cgit/pyside/pyside-setup.git |
| SymPy (the algebra behind worked steps) | 1.14.0 | BSD-3-Clause | the same | https://github.com/sympy/sympy |
| mpmath (50-digit functions) | 1.3.0 | BSD-3-Clause | the same | https://github.com/mpmath/mpmath |
| QtAwesome | 1.4.2 | MIT | the same | https://github.com/spyder-ide/qtawesome |
| QtPy (needed by QtAwesome) | 2.4.3 | MIT | the same | https://github.com/spyder-ide/qtpy |
| packaging (needed by QtPy) | 26.4 | Apache-2.0 OR BSD-2-Clause | BSD-2-Clause | https://github.com/pypa/packaging |
| pytest (tests only, never shipped) | 9.2.0 | MIT | the same | https://github.com/pytest-dev/pytest |

SymPy's own LICENSE names a few smaller parts inside it, all BSD or MIT; the whole file is in
`licenses/`. The .deb and the Arch package use the distribution's copies, at its versions.

## In the RPM and the AppImage only

| item | version | licence | source |
|---|---|---|---|
| CPython, from python-build-standalone | 3.12.16, release 20261211 | Python-2.0.1, with the licences in `licenses/python/` for the libraries compiled in | https://github.com/astral-sh/python-build-standalone |
| libxcb-cursor (AppImage only; the Flatpak builds 0.1.5) | the build machine's | MIT | https://xcb.freedesktop.org |

## Inside PySide6's files

| item | licence | texts |
|---|---|---|
| Qt 6.12.1 | LGPL-3.0-only | `licenses/qt/LICENSES/` |
| what Qt carries (HarfBuzz, FreeType, PCRE2, libpng and others) | each its own | `licenses/qt/ATTRIBUTIONS.txt` |
| ICU | Unicode-3.0 | `licenses/qt/LICENSES/Unicode-3.0.txt` |

## In this repository

| item | version | licence | where | licence text |
|---|---|---|---|---|
| Inter (Regular, SemiBold) | 4.1 | SIL OFL 1.1 | `src/phosphor_calculator/assets/fonts/` | beside the fonts, and `licenses/Inter-OFL-1.1.txt` |
| Phosphor Signs, two signs made from Inter | 0.2.0 | SIL OFL 1.1 | the same folder | the same |
| Phosphor Icons font (inside QtAwesome) | 1.3.0 | MIT | comes with QtAwesome | `licenses/Phosphor-Icons-MIT.txt` |
| the icon and its lettering (drawn from Inter ExtraBold) | 0.2.0 | trademark ([TRADEMARKS.md](TRADEMARKS.md)) | `data/`, `src/phosphor_calculator/assets/` | n/a |

QtAwesome's wheel has no separate licence file for the Phosphor Icons font, so the MIT text was read
from the upstream project, github.com/phosphor-icons/core.

## Not used

No QtNetwork, QtWebEngine or QtPdf. No model and no llama.cpp. No spreadsheet or office engine.
