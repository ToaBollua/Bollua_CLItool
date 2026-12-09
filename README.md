# Bollua_CLItool

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Cross-Platform](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-00C853?style=flat-square)
![Zero Deps](https://img.shields.io/badge/Dependencies-Stdlib%20Only-00E5FF?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

**Bollua_CLItool** is a multipurpose, menu-driven CLI launcher that installs, isolates, and runs open-source GitHub tools (pentesting, OSINT, and everyday utilities) through **pre-built interactive presets**—so you don't have to memorize giant flag chains every time you open a terminal.

> **Disclaimer:** Built for personal learning, authorized labs, and educational purposes only. I am not responsible for any misuse—if you break something you don't own, you're on your own.

---

## What's New in v2.0

- **Modular Architecture (`core/` + `runners/`):** Clean separation between the declarative tool catalog, installer, persistent settings, and interactive preset runners (zero external pip dependencies required to run the toolkit itself).
- **Pre-built Flag Presets & Command Preview:** Pick a preset (e.g. *Quick Banner Check*, *Database Enumeration*, *Deep Audit*), inspect the exact `[CMD]` line before it runs, and fire it in one keypress.
- **PEP 668-Safe Isolated Virtualenvs:** Tools with `requirements.txt` or extra dependencies automatically get their own `.venv` inside their tool directory instead of breaking modern Linux system Python.
- **Persistent Settings (`~/.CLItool/config.json`):** Change your clone directory, update all installed tools (`git pull`), uninstall tools cleanly, or toggle command confirmation.
- **Cross-Platform:** Works on Linux (Arch, Debian/Ubuntu, Fedora), Windows (PowerShell), and macOS.

---

## Included Subsystems

| Subsystem | Tools |
| :--- | :--- |
| **Pentesting / OSINT** | `sqlmap` (preset launcher), `pagodo` (Google Dorks), `EmailAll`, `MAC_changer` (built-in cross-platform spoofer), `DDoSRipper` |
| **Calculation** | `calculator`, `IMC` (BMI), `watch` |
| **Utilities** | `QRcode`, `barcode` |

---

## Quick Start

```bash
git clone https://github.com/ToaBollua/Bollua_CLItool.git
cd Bollua_CLItool
python3 main.py
```

Run the unit tests:
```bash
python3 -m unittest discover -s tests -v
```

---

## Project Structure

```text
Bollua_CLItool/
├── main.py                # Interactive root terminal & menus
├── banner.py              # Rotating retro ASCII banners
├── core/
│   ├── catalog.py         # Declarative GitHub tool registry
│   ├── config.py          # Persistent JSON config & OS helpers
│   └── installer.py       # Git clone/update/uninstall + per-tool .venv
├── runners/
│   └── tools.py           # Preset-driven command builders & validators
├── tests/
│   └── test_toolkit.py    # Unit test suite
└── LICENSE                # MIT License
```

---

Pull requests, tool suggestions, and feedback are always welcome.

~ **Bollua** // *GlitchPoint Studios*
