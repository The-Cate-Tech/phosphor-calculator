# Privacy

Phosphor Calculator makes no network connections. None.

- No telemetry, no analytics, no crash reports.
- No update checks. You update it when you choose to.
- No accounts, no sign-in, no online help.
- No sum, problem, file or document leaves your computer.

## How you can check

- `tests/test_no_network.py` reads every Python file in `src/` and `scripts/` and fails if any
  imports something that can reach a network.
- Every push runs the self-test with networking taken away (`unshare -rn`), and it passes.
- The Flatpak is not given network access at all: `flatpak info --show-permissions
  io.github.the_cate_tech.PhosphorCalculator`.

## The Phosphor link

One file, `link.py`, may use Python's `socket` module, for the switch "Let Phosphor use P-Calc" in
the menu. **It is off until you turn it on.** It opens a socket file in your private runtime
folder that only your user can open. It has no address and no port, so no network can reach it. A
program that can open it may ask for a sum or a worked solution. It can't see your history, your
memory or your display. What it offers is in [CONNECTIONS.md](CONNECTIONS.md); a test holds the
file to this kind of socket.

## What is stored on your computer

- **Settings**: `~/.config/phosphor-calculator/settings.json`: thousands commas, whether history is
  kept, whether the scientific keys are open, degrees or radians, whether the link is on, and the
  window's size.
- **History**: `~/.local/share/phosphor-calculator/history.json`: the last 200 sums with their
  results, and the memory value. Only you can read it (mode 0600). Turn it off or clear it from the
  menu; either takes effect straight away.

Both follow `XDG_CONFIG_HOME` and `XDG_DATA_HOME`. The Flatpak keeps them under
`~/.var/app/io.github.the_cate_tech.PhosphorCalculator/`. Problems you type into "Solve with steps"
are not stored.

"Open in Doc-Docs" writes the document into your Documents folder, so you can find it again. A saved PDF or document holds the problem,
the working and the program's name and version. It does not hold your name or your computer's.

## The solver's own process

Worked steps are made by a second copy of the program that lives for a few seconds (D27). It gets
the problem and gives back the steps, through a pipe. It writes no files.

## The clipboard

Read only when you paste, written only when you copy. Pasted text is cleaned and parsed, never run.

## Not built yet

Reading equations from pictures will need a local model, on this computer only and off until you
turn it on. This page will say how before it ships.
