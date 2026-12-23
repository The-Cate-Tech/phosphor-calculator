# Licensing

- **Phosphor Calculator**: GPL-3.0-or-later, copyright Dennis Godowsky. Full text in
  [LICENSE](../LICENSE). Every source file carries an SPDX line and a copyright line.
- **The store listing** (`data/*.metainfo.xml`): CC0-1.0, because software stores copy and combine
  listings. It covers that one file.
- **Names and icon**: trademarks, see [TRADEMARKS.md](../TRADEMARKS.md).
- **Everything else** is listed with versions, licences and sources in
  [THIRD-PARTY.md](../THIRD-PARTY.md). All of it may be combined with GPL-3.0-or-later.

This is a careful reading, not legal advice.

## What each package owes, and where it is met

| package | carries | so it includes |
|---|---|---|
| RPM, AppImage | Python, Qt, PySide6, ICU, SymPy, mpmath, QtAwesome and more | `doc/` inside it: every licence text, Qt's own third-party notices, Python's, and `SOURCES.txt` with where each part's source is and a written offer |
| AppImage also | libxcb-cursor from the build machine | its MIT licence |
| Flatpak | the same without Python | the same under `/app/share/licenses/` |
| .deb, Arch | the calculator and its fonts only | the GPL reference and the fonts' licence; the rest are the distribution's packages with their own |

**Qt and PySide6** are offered under a choice of licences and used here under LGPL-3.0-only. That
asks for: the licence texts, a notice that Qt is used, the source (linked in `SOURCES.txt`), and
that you can swap in your own build of Qt. You can: Qt's libraries are separate `.so` files, not
built into the program, and nothing checks or locks them. Nothing in Qt is modified; the parts the
calculator never loads are left out.

**The fonts.** Inter is under the SIL Open Font License 1.1. Phosphor Signs holds two signs made
from Inter's shapes, so the OFL requires that it stays under the OFL and does not use the name
Inter if that is reserved; it has its own name either way. Its script is
`scripts/make-signs-font.py`.

**Notices** for what is inside Qt and Python are in `licenses/qt/` and `licenses/python/`, collected
from Qt's and python-build-standalone's own records by `scripts/update-notices.py`. A test fails if
they were collected for other versions than the ones shipped. A few of Qt's notices may be for
parts not compiled into the Linux libraries: too many is better than one too few.
