# Privacy

Phosphor Calculator makes no network connections. None.

- No telemetry, no analytics, no crash reports.
- No update checks. You update it when you choose to.
- No accounts, no sign-in, no online help.
- No file, image or equation leaves your computer.

`tests/test_no_network.py` enforces this: it reads every Python file in `src/` and
`scripts/` and fails if any imports a networking module (socket, ssl, http, urllib,
requests, httpx, aiohttp, asyncio, QtNetwork, QtWebSockets, QtWebEngine and others). The
list of files allowed to do so is empty today.

## What is stored on your computer

- **Settings**: `~/.config/phosphor-calculator/settings.json`: thousands grouping, whether
  history is kept, window size and place, and (from 0.2) whether the scientific panel is
  open.
- **History**: `~/.local/share/phosphor-calculator/history.json`: the last 200 sums, each
  with its exact result, and the memory value. Readable only by you (mode 0600). Turn it
  off or clear it from the menu; either removes the file's contents straight away.

Both respect `XDG_CONFIG_HOME` and `XDG_DATA_HOME`.

## The clipboard

Read only when you paste, written only when you copy. Pasted text is treated as untrusted:
it is cleaned and parsed, never executed.

## The one exception, not built yet

Step 5 adds an optional local model for reading equations out of images and scans. It will
talk to a model over **loopback only** (127.0.0.1), either a `llama-server` started by the
plug-in or a Phosphor already running on this PC. It is off until you turn it on, it lives
in one module, and that module refuses any address that is not loopback. The model reads
and explains; the maths engine computes (D1, D3 in [DECISIONS.md](DECISIONS.md)).
