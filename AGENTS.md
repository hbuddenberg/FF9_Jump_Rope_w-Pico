# AGENTS.md

Guidance for OpenCode sessions working in this repo. Read this before editing.

## What this repo is

CircuitPython **firmware for a Raspberry Pi Pico W** that emulates a gamepad to
automate the Final Fantasy IX jump-rope minigame. It is **not** a normal Python
application: there is no package manager, no dependencies to install, and no local
runtime. `board`, `digitalio`, and `usb_hid` are CircuitPython libraries that
exist only on the device.

Consequences an agent must internalize:

- You **cannot run or test this code locally.** There are no tests, no test
  runner, no linter, no typechecker, and no CI. Do not invent commands like
  `pytest`, `ruff`, or `python code.py` — they will fail.
- "Running" means copying `boot.py` + `code.py` onto the Pico W's `CIRCUITPY`
  drive and watching serial output. Verification is manual, on hardware.
- No commits and no remote exist yet as of this writing.

## File roles (CircuitPython semantics matter)

- `boot.py` — runs **once at boot, before USB enumerates.** Anything that must be
  in place before the USB device appears (the spoofed VID/PID, the custom HID
  report descriptor, `usb_hid.enable(...)`) lives here and **only here**. Moving
  it into `code.py` silently breaks enumeration.
- `code.py` — the main loop. Runs after `boot.py` each (re)boot.
- `settings.toml` — CircuitPython env/secrets file (`CIRCUITPY_WIFI_*`,
  `CIRCUITPY_WEB_API_PASSWORD`). Currently placeholder empties. **There is no
  `.gitignore`**, so be careful not to commit real secrets if they get filled in.

## Target platform: Nintendo Switch, not PS1/PS2

The actual USB target is a **Nintendo Switch** controller. `boot.py` spoofs a
HORI HORIPAD S (`vid=0x0F0D`, `pid=0x00C1`) and ships a custom 8-byte
`SWITCH_DESCRIPTOR`. The matching 8-byte report layout is hardcoded in
`code.py` (`NEUTRAL`, `PRESS_A`, `PRESS_B`).

The README's "PS1/PS2/emulador" line is **wrong**; trust the code. If you touch
either the HID descriptor in `boot.py` or the report bytes in `code.py`, you must
keep them consistent with each other or USB enumeration / input breaks silently.

## The timing engine is hand-tuned — don't refactor casually

`code.py` is a calibrated state machine built around the FF9 jump-rope rhythm.
The constants `latency`, `a`, `b`, `c`, `d`, `e`, `g`, `g2`, and `delay` were
tuned by hand against the real game. Phase transitions inside `wait()` fire at
specific jump counts (`i == 21, 51, 101, 201, 260, 301, 500/800, 600/900`) that
mirror the game's difficulty ramps.

- `balancer` accumulates drift (`balancer += currentInterval - full_time`) on
  purpose — it is intentional drift elimination, not a bug to "fix".
- The hybrid wait uses `time.sleep()` for the bulk then a busy-wait spin on
  `time.monotonic()` for the last slice. Note: the README claims
  `time.monotonic_ns()`; the code uses `time.monotonic()`. Trust the code.
- Renaming, reordering, or "simplifying" these will almost certainly desync the
  bot. Change calibration constants only with a reason, one at a time.

## Documentation caveats

The README is aspirational/partially inaccurate. Known divergences from the
executable source:

- Target platform is Switch, not PS1/PS2 (see above).
- Uses `time.monotonic()`, not `time.monotonic_ns()`.
- References `setup_repo.py`, which **does not exist** in the repo.

Prefer the code as source of truth and fix the README rather than the code when
they disagree.
