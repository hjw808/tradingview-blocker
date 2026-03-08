# TradingView Blocker

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)
![Tests](https://github.com/hjw808/tradingview-blocker/actions/workflows/test.yml/badge.svg)

A Windows system-tray application that enforces trading discipline by automatically detecting and killing the TradingView desktop app during configured blocked hours. Runs silently in the background with a live status icon and blunt deterrent popups.

> Built as a personal productivity tool after recognising I was checking charts during work hours. The solution: make it impossible.

---

## Demo

<!-- Replace with a real screenshot or GIF of the tray icon -->
![Tray icon showing red blocking state and green allowed state](docs/demo.png)

---

## Features

- **Time-based blocking** — kills TradingView between 8:00 AM and 5:30 PM Brisbane time
- **Live system tray icon** — red X when blocking, green checkmark when allowed
- **Context menu** — shows current Brisbane time, status, and daily block count
- **Deterrent popups** — blunt self-addressed notifications appear on each block trigger
- **Headless launch** — runs via VBScript with no console window
- **One-click startup** — batch script registers the app in Windows Startup folder
- **Thread-safe** — three concurrent threads (monitor, icon updater, tray event loop)

---

## Requirements

- Windows 10 / 11
- Python 3.9+
- [TradingView desktop app](https://www.tradingview.com/desktop/)

---

## Installation

**1. Clone the repository**
```bash
git clone https://github.com/hjw808/tradingview-blocker.git
cd tradingview-blocker
```

**2. Install dependencies**

Double-click `install.bat`, or run manually:
```bash
pip install -r requirements.txt
```

**3. Start the blocker**

Double-click `start_blocker.vbs` — the app runs silently in the background with no console window. A tray icon appears in the system tray.

**4. (Optional) Run on Windows startup**

Double-click `add_to_startup.bat` to register the blocker so it launches automatically when you log in.

---

## Usage

Right-click the system tray icon to see:

- Current blocking status and Brisbane time
- Number of blocks triggered today
- The configured schedule (8:00 AM – 5:30 PM)
- **Quit** option to stop the blocker

To stop: right-click the tray icon → **Quit**.

---

## Configuration

Edit the constants at the top of `blocker.py`:

```python
BLOCKED_START_HOUR   = 8    # 8:00 AM
BLOCKED_START_MINUTE = 0
BLOCKED_END_HOUR     = 17   # 5:30 PM
BLOCKED_END_MINUTE   = 30
BRISBANE_TZ          = ZoneInfo("Australia/Brisbane")
CHECK_INTERVAL       = 2    # seconds between process scans
```

---

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The test suite covers time-based blocking logic, process kill behaviour, icon generation, and the monitor loop — including edge cases like `AccessDenied`, `ZombieProcess`, and `None` process names.

---

## Tech Stack

| Concern | Library |
|---|---|
| System tray & menu | `pystray` |
| Icon rendering | `Pillow` (PIL) |
| Process management | `psutil` |
| Timezone handling | `zoneinfo` (stdlib) |
| GUI popups | `tkinter` (stdlib) |
| Concurrency | `threading` (stdlib) |
| Headless launch | VBScript + `pythonw` |
| Startup registration | Batch + PowerShell COM |

---

## Project Structure

```
tradingview_blocker/
├── blocker.py            # Main application
├── install.bat           # Installs pip dependencies
├── start_blocker.vbs     # Headless launcher (no console window)
├── add_to_startup.bat    # Registers app in Windows Startup folder
├── requirements.txt      # Runtime dependencies
├── requirements-dev.txt  # Dev/test dependencies
└── tests/
    └── test_blocker.py   # Pytest test suite
```

---

## License

MIT — see [LICENSE](LICENSE).
