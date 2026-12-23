# Testing

```bash
make test
```

327 tests, without a screen. They never touch your settings or history: each gets folders of its
own (`tests/conftest.py`).

## Tested for 0.2.0, on 2026-12-23

Everything here ran in containers: the distribution's real userland, on the kernel of the machine
that built it. A container is not a virtual machine and not your computer. What that leaves out is
listed below, plainly.

| | Rocky 10.3 | RHEL 10.3 (UBI) | Fedora 45 | Debian 13 | Arch |
|---|---|---|---|---|---|
| all 327 tests | yes, Python 3.12 | no | yes, Python 3.15 | yes, Python 3.13, and with Debian's own Qt 6.8 | yes, Python 3.14 |
| `install.sh`, self-test, uninstall | yes | no | yes | yes | yes |
| self-test with networking removed (`unshare -rn`) | yes | no | yes | yes | yes |
| its package on a clean system: install, self-test, remove | RPM | RPM, see below | RPM | .deb | PKGBUILD |

All tests also pass on Python 3.10 and 3.11.

- **The RPM was built on Rocky 10.3 with no network.** Its store listing passes `appstreamcli`,
  `desktop-file-validate` and the suite's `phosphor-packages audit`, except for the pictures, which
  can only be fetched once this repository is public.
- **RHEL**: Red Hat's free UBI image leaves out a few libraries that RHEL's AppStream has
  (libxcb-cursor and its neighbours), so those came from Rocky. The rest was Red Hat's.
- **In a real GNOME session** (Wayland, no monitor attached, driven by simulated keys and clicks):
  the RPM in GNOME 49 on Rocky 10.3 and in GNOME 51 on Fedora 45; the AppImage and the Flatpak on
  Fedora 45. Typing, the menu, the right-click menu, the arrow, solving, GNOME's own save dialog,
  the Phosphor link, closing and reopening, a 1366×768 screen, 200% size, and X11 through Xwayland.
- **The Flatpak** was built from its pinned sources and passes the self-test inside its sandbox.
- **Random input**: 180,000 random sums and 3,400 random problems for the step solver, no crash and
  no wrong line; 4,000 scientific answers compared with the C library, no difference.
- **Exported documents** were opened in LibreOffice with and without its formula editor.

## What GNOME showed that the automated tests had not

A white title bar over the dark window, a window that started at its smallest width, a scientific
panel that opened far too wide, a right-click menu in giant letters, and a cut-off word in the
Method box. All fixed, and all but the title bar now have a test.

## What has NOT been tested

- **A real computer.** No physical screen, graphics card, touch screen or fractional scaling.
- **SELinux enforcing.** Containers here have none. The package's libraries were checked for the two
  things SELinux usually objects to (text relocations and executable stacks) and have neither.
- **KDE Plasma** and any other desktop than GNOME.
- **GNOME Software**: how the listing looks and installs from there.
- **The real Phosphor Doc-Docs** opening a document from here, and Phosphor using the link.
- **A screen reader.** Every key has a spoken name; nobody has listened to it.
- **A real European keyboard.** The number pad's comma is taken as a decimal point (tested with a
  simulated key). A comma typed on the main keys still only separates thousands (D11).
- **Rocky, RHEL or Alma 9 and older, and ARM.** Not supported by the packages.

## Checking a package yourself

`phosphor-calculator --selftest` works out sums, solves a problem, draws the window without showing
it, makes a PDF and a document, and says "all fine". It uses a temporary folder and touches nothing
of yours.
