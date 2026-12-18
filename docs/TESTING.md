# Testing

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen python -m pytest -q
```

The suite runs headless. It never touches your real settings or history: every test gets
its own temporary `XDG_CONFIG_HOME` and `XDG_DATA_HOME` (`tests/conftest.py`).

Screenshots: `python scripts/screenshots.py [folder]`. Icon PNGs: `python scripts/render_icons.py`.

## What the tests cover (0.1.0)

160 tests, all passing on 2026-12-18 (Ubuntu 24.04 container, Python 3.13.18, PySide6 6.12.1).
A clean, non-editable `pip install .` into a fresh virtual environment was also checked: it
starts, loads the icon and the Inter font, and works out 0.1 + 0.2 = 0.3.

- **Arithmetic** (`test_basic.py`): the brief's 0.1 + 0.2 = 0.3; order of operations;
  brackets; implicit multiplication; unary signs; phone-style percent; thousands commas
  accepted only when well-formed; powers of ten; errors with a reason and a position;
  size limits on pasted input; no `eval`, `exec` or `compile` in the engine.
- **Formatting** (`test_formatting.py`): terminating results in full, non-terminating
  rounded half-even to 16 significant digits, grouping, the fraction line, very large and
  very small results.
- **Window** (`test_ui.py`), driven through Qt's offscreen platform: keypad, keyboard
  mapping (`*` `/` `-` `x`), Enter and `=`, Esc, backspace, new-sum-after-result, carrying
  on from a result, exact carry-over of 1/3, tape reuse, memory keys, history persistence
  across windows, switching history off, grouping toggle, copy and paste.
- **Rules** (`test_no_network.py`, `test_headers.py`, `test_icons.py`, `test_icon_art.py`,
  `test_packaging.py`): no networking import anywhere; SPDX and copyright lines on every
  file; every `ph.` icon name exists; icons are plain SVG and the PNGs match the SVGs;
  version, desktop file and metainfo agree with each other.

## What has NOT been tested

Said plainly, because a green test run on a build container is not the same as working on
your desktop.

- **Not run on Rocky Linux 10, RHEL 10 or Fedora.** Everything above ran in an Ubuntu
  24.04 container with Python 3.13 and PySide6 6.12.1, offscreen.
- **Not run on Debian or Arch.**
- **No real display.** Rendering was checked through offscreen screenshots only: no
  Wayland session, no X11 session, no HiDPI screen, no KDE or GNOME panel.
- **`install.sh` has not been run end to end** on any distribution. It is syntax-checked
  with `bash -n` and nothing more.
- **The .desktop file and metainfo are not validated** with `desktop-file-validate` or
  `appstreamcli` (neither tool is in the build container).
- **No AppImage, Flatpak or tarball has been built.** Those are step 6.
- **Scientific mode, worked steps, the model plug-in and reading files do not exist yet**,
  so two of the brief's required tests (wrong model output still shows the engine's
  numbers; a misread equation cannot be solved unconfirmed) have nothing to test until
  steps 4 and 5.
- **Python 3.10, 3.11 and 3.12** are claimed by `requires-python` but only 3.13 was run.
- **Accessibility with a screen reader** was not tried; buttons carry accessible names.
- **shellcheck** was not run on `install.sh` (not in the build container).
- **The icon has not been seen on a real KDE or GNOME panel**, only rendered by Qt.

When the GitHub Actions workflow (`.github/workflows/tests.yml`) first runs after the
push, the container rows above become real evidence, and this list gets shorter.
