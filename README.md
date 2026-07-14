# FF9 Jump Rope Bot (Raspberry Pi Pico W)

CircuitPython firmware for a Raspberry Pi Pico W that emulates a USB gamepad and automates the Final Fantasy IX jump-rope minigame (the Vivi scene in Alexandria), reaching ~1000 consecutive jumps.

Read this in: **English** | [Español](README.es.md)

![version](https://img.shields.io/badge/version-1.0.0-blue) ![platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20Pico%20W-c90035) ![framework](https://img.shields.io/badge/framework-CircuitPython-3751D6) ![target](https://img.shields.io/badge/target-Nintendo%20Switch-e60012) ![language](https://img.shields.io/badge/language-Python%20(CircuitPython)-3776AB) ![use](https://img.shields.io/badge/use-educational%2Fpersonal-orange)

## Overview

This project turns a Raspberry Pi Pico W into a USB HID gamepad that plays the FF9 jump-rope minigame on a **Nintendo Switch** console (not PS1/PS2/emulator). At boot the Pico W presents itself as a **HORI HORIPAD S** controller (`VID = 0x0F0D`, `PID = 0x00C1`), then runs a hand-calibrated timing state machine that presses the jump button in sync with the game's rhythm.

The timing engine mirrors the game's difficulty ramps: the interval between presses changes at specific jump counts as the minigame speeds up and slows down. A drift-compensation accumulator keeps the timing aligned over long runs, and a small RAM telemetry buffer keeps the last ~100 jump-log entries for crash analysis.

## Hardware requirements

- **Raspberry Pi Pico W** (the Pico W is required for the USB HID behavior used here).
- A **USB cable (data + power)** to connect the Pico W to the Nintendo Switch dock or a Switch USB port.
- A **Nintendo Switch** running **Final Fantasy IX**.

## Installation

### 1. Install CircuitPython on the Pico W

1. Hold **BOOTSEL** while plugging the Pico W into a computer. It mounts as a drive named `RPI-RP2`.
2. Download the CircuitPython UF2 for the Pico W from [circuitpython.org/board/raspberry_pi_pico_w/](https://circuitpython.org/board/raspberry_pi_pico_w/).
3. Drag the UF2 file onto the `RPI-RP2` drive. The board reboots and re-enumerates as a drive named **`CIRCUITPY`**.

### 2. Copy the firmware files

Copy **both** `boot.py` and `code.py` onto the **root** of the `CIRCUITPY` drive.

> **`boot.py` must be in place before `code.py` will work.** `boot.py` runs once at boot, *before* USB enumerates, and is the only place the spoofed VID/PID, the custom HID report descriptor, and the `usb_hid.enable(...)` call live. If `boot.py` is missing or was added without a reboot, the board will not enumerate as a HORI HORIPAD S and the bot cannot function. Moving this logic into `code.py` breaks USB enumeration silently.

### 3. Configure `settings.toml`

Create or edit `settings.toml` on the `CIRCUITPY` drive with the three environment keys. The defaults ship empty:

```toml
CIRCUITPY_WIFI_SSID = ""
CIRCUITPY_WIFI_PASSWORD = ""
CIRCUITPY_WEB_API_PASSWORD = ""
```

> **WiFi is optional.** These keys are only needed for CircuitPython's web workflow / web serial editor. The bot itself does not require network access and runs fully offline.

### 4. Eject and reboot

Eject the `CIRCUITPY` drive. On reboot the Pico W enumerates as a **HORI HORIPAD S** controller (`VID = 0x0F0D`, `PID = 0x00C1`).

### 5. Connect to the Switch

Plug the Pico W into the Nintendo Switch (dock or console USB port) using a data-capable USB cable.

### 6. (Optional) Open the serial console

You can watch the countdown and telemetry in the CircuitPython serial console — via the [Mu editor](https://codewith.mu/), `screen` / `minicom`, or the web serial editor. The serial console is not required for the bot to run, but it is how you see the countdown and read telemetry on a crash.

## Usage

Once connected and powered on, the bot runs automatically through three phases:

1. **USB handshake (~15 s):** the bot sends a B press, then blinks the LED while the Switch recognizes the emulated controller.
2. **Countdown:** a 10-second countdown followed by a 5-second countdown, during which the operator should position **Vivi** at the jump-rope girl and advance any dialogue with A presses.
3. **Jump loop:** the bot triggers the first physical jump with an A press, waits the calibrated latency (`0.761 s`), then runs the jump loop from jump `1` up to `1004`.

On success the bot prints a 1000-jumps-complete message. If you press **Ctrl+C** in the serial console, the bot dumps the last ~100 jump-log entries from the RAM telemetry buffer and stops. On any exit the bot sends a neutral report and turns the LED off.

## How it works

- **Calibrated state machine.** `code.py` is a hand-tuned state machine built around the FF9 jump-rope rhythm. Calibration constants define the per-phase interval between jumps.
- **Phase transitions tied to the game's ramps.** Inside `wait(i)`, the interval changes at specific jump counts that mirror the minigame's difficulty: `1`, `21`, `51`, `101`, `201`, `260`, `301`, `500`, `600`, `800`, `900`.
- **Hybrid wait.** The wait routine uses `time.sleep()` for the bulk of each interval, then a busy-wait spin loop on `time.monotonic()` for the final ~5 ms slice. The code uses `time.monotonic()` (seconds) — not nanosecond precision.
- **Drift compensation.** A `balancer` accumulator deliberately tracks accumulated drift (`balancer += currentInterval - full_time`) and corrects it. This is intentional drift elimination, not a bug.

## Configuration / calibration note

The constants in `code.py` — `latency`, `a`, `b`, `c`, `d`, `e`, `g`, `g2`, and `delay` — were tuned by hand against the real game:

```python
latency = 0.761
a = 0.667
b = 0.532
c = 0.466
d = 0.433
e = 0.383
g = 0.400
g2 = 0.4003
delay = 0.1
```

These are **not user-friendly knobs**. They are advanced calibration values. Changing them may desync the bot from the game. If you must retune (for example for a console with different input latency), change **one constant at a time, with a reason**, and test on hardware.

## Troubleshooting

- **Timing instability / dropped jumps.** Use a high-quality, data-capable USB cable and ensure the Pico W receives stable 5 V power. Poor cabling or sagging power shifts the effective timing.
- **The Switch does not recognize the controller.** Make sure `boot.py` is present on the `CIRCUITPY` drive and that the board was rebooted *after* copying it. USB identity is configured once at boot; a missing or stale `boot.py` means the board will not enumerate as a HORI HORIPAD S.
- **Falls short of 1000 jumps.** The constants are calibrated against a specific setup. Per-console input latency may require retuning (see above — one constant at a time).

## Project files

- **`boot.py`** — runs once at boot, before USB enumerates. Defines the spoofed VID/PID, the custom 8-byte Switch HID report descriptor, and `usb_hid.enable(...)`.
- **`code.py`** — the main loop. The calibrated jump-rope timing state machine, phase logic, drift compensation, and telemetry buffer.
- **`settings.toml`** — CircuitPython environment/secrets file (WiFi/web-API keys; empty by default, optional for the bot).
- **`README.md`** — this document (English).
- **`README.es.md`** — Spanish version of this document.

## Limitations / disclaimer

- **No automated tests, CI, linter, or typechecker.** `board`, `digitalio`, and `usb_hid` are CircuitPython libraries that exist only on the device, so there is no local runtime. Verification is manual, on real hardware (copy files to `CIRCUITPY`, watch the serial console / LED).
- This project is intended for **educational and personal use**. No formal `LICENSE` file is present in the repository.
- The author is not responsible for any misuse. Automating input on a console you do not own, or in violation of a game's terms, is your responsibility.

## Credits

Developed by **Hans-Dieter**.
