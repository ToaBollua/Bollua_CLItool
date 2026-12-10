# Bollua_CLItool

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Cross-Platform](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-00C853?style=flat-square)
![Zero Deps](https://img.shields.io/badge/Dependencies-Stdlib%20Only-00E5FF?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

**Bollua_CLItool** is a multipurpose, menu-driven CLI launcher that installs, isolates, and runs real-world **Pentesting, OSINT, and Network/Media CLI tools** through **pre-built interactive presets**—so you never have to memorize giant flag chains every time you open a terminal.

> **Disclaimer:** Built for personal learning, authorized labs, and educational purposes only. I am not responsible for any misuse—if you break something you don't own, you're on your own.

---

## Highlights (v2.1)

- **Zero Toy Bloat:** Focused strictly on genuinely useful security, OSINT, networking, and media tools.
- **Pre-Built Flag Presets & `[CMD]` Preview:** Pick a preset (*Quick Scan*, *Service & Scripts*, *DB Enum*, *Found-Only OSINT*, *MP3 Audio*, etc.), review the exact generated command, and execute with one keypress.
- **PEP 668-Safe Isolated Virtualenvs:** Both `git`-cloned repos (`sqlmap`, `Sublist3r`, `EmailAll`, `pagodo`) and `pip`-installed tools (`sherlock`, `holehe`) run inside their own isolated `.venv` without touching your system Python.
- **Built-In Pure-Python Utilities:** Includes an instant **DNS + HTTP Security Header Auditor** (`http_audit`), a **Concurrent TCP Port Probe** (`port_probe`), and a **Cross-Platform MAC Spoofer** (`MAC_changer`) with zero external dependencies.
- **Persistent Settings (`~/.CLItool/config.json`):** Change clone directory, bulk-update installed tools (`git pull` / `pip -U`), uninstall cleanly, or toggle command confirmation.

---

## Included Subsystems

| Subsystem | Tools |
| :--- | :--- |
| **Pentesting & Recon** | `nmap` (4 presets), `sqlmap` (4 presets), `Sublist3r` (3 presets), `MAC_changer` (built-in), `DDoSRipper` |
| **OSINT & Intelligence** | `sherlock` (400+ platforms), `holehe` (120+ email checks), `EmailAll`, `pagodo` |
| **Network & Media Utilities** | `yt-dlp` (MP4/MP3/Playlist presets), `http_audit` (built-in DNS + security headers), `port_probe` (built-in TCP scanner) |

---

## Quick Start

```bash
git clone https://github.com/ToaBollua/Bollua_CLItool.git
cd Bollua_CLItool
python3 main.py
```

Run the unit & live smoke test suite:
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
│   ├── catalog.py         # Declarative tool registry (git / pip / host / builtin)
│   ├── config.py          # Persistent JSON config & OS helpers
│   └── installer.py       # Git/pip installer, isolated .venv manager & updater
├── runners/
│   └── tools.py           # Preset-driven command builders, validators & built-ins
├── tests/
│   └── test_toolkit.py    # Unit & ephemeral-server smoke tests
└── LICENSE                # MIT License
```

---

Pull requests, tool suggestions, and feedback are always welcome.

~ **Bollua** // *GlitchPoint Studios*
