"""Preset-driven interactive runners with safe command building and validation."""

from __future__ import annotations

import platform
import re
import shlex
import subprocess
from pathlib import Path
from typing import Callable

from core.catalog import TOOL_CATALOG
from core.config import CYAN, GREEN, RED, YELLOW, ToolkitConfig, is_admin
from core.installer import ToolInstaller

MAC_REGEX = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
IFACE_REGEX = re.compile(r"^[a-zA-Z0-9_.:-]{1,32}$")
SQLMAP_TECHNIQUES = set("BEUSTQ")


def build_sqlmap_command(
    python_bin: str,
    target: str,
    preset: str = "quick",
    technique: str = "",
    dbms: str = "",
    level: str = "",
    risk: str = "",
) -> list[str]:
    """Build a valid sqlmap CLI invocation with proper long flags."""
    cmd = [python_bin, "sqlmap.py", "-u", target.strip(), "--batch"]

    if preset == "quick":
        cmd.extend(["--level=1", "--risk=1", "--banner"])
    elif preset == "enum":
        cmd.extend(["--level=2", "--risk=1", "--dbs", "--current-user", "--current-db"])
    elif preset == "deep":
        cmd.extend(["--level=5", "--risk=3", "--dbs", "--tables", "--random-agent"])
    else:
        clean_tech = "".join(ch for ch in technique.upper() if ch in SQLMAP_TECHNIQUES)
        if clean_tech:
            cmd.append(f"--technique={clean_tech}")
        if dbms.strip():
            cmd.append(f"--dbms={dbms.strip()}")
        if level.isdigit() and 1 <= int(level) <= 5:
            cmd.append(f"--level={level}")
        if risk.isdigit() and 1 <= int(risk) <= 3:
            cmd.append(f"--risk={risk}")

    return cmd


def validate_mac(mac: str) -> bool:
    return bool(MAC_REGEX.match(mac.strip()))


def validate_iface(iface: str) -> bool:
    return bool(IFACE_REGEX.match(iface.strip()))


class ToolRunner:
    def __init__(
        self,
        config: ToolkitConfig,
        installer: ToolInstaller,
        clear_fn: Callable[[], None],
    ) -> None:
        self.config = config
        self.installer = installer
        self.clear_fn = clear_fn

    def _pause(self, msg: str = "\n[!] Press Enter to return...") -> None:
        input(msg)

    def _execute(self, cmd: list[str], cwd: Path | None = None, label: str = "tool") -> None:
        rendered = " ".join(shlex.quote(part) for part in cmd)
        print(f"\n{CYAN}[CMD] {rendered}{GREEN}")
        if self.config.confirm_before_run:
            ans = input(f"{YELLOW}[?] Execute this command? (Y/n) >> {GREEN}").strip().lower()
            if ans == "n":
                print("[-] Execution cancelled.")
                self._pause()
                return

        print(f"[SYS] Running {label}...\n")
        try:
            subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=False)
        except FileNotFoundError as exc:
            print(f"{RED}[ERR] Executable not found: {exc}{GREEN}")
        self._pause()

    def run_generic(self, tool_name: str) -> None:
        spec = TOOL_CATALOG[tool_name]
        tdir = self.installer.tool_dir(tool_name)
        script = tdir / spec.entrypoint
        self.clear_fn()

        if not script.exists():
            print(f"{RED}[ERR] Missing entrypoint '{spec.entrypoint}' in {tdir}{GREEN}")
            self._pause()
            return

        py = self.installer.tool_python(tool_name)
        self._execute([py, str(script)], cwd=tdir, label=tool_name)

    def run_sqlmap(self) -> None:
        self.clear_fn()
        print("----- SQLMAP PRESET LAUNCHER -----")
        target = input("Target URL (e.g. http://target/page.php?id=1) >> ").strip()
        if not target:
            print(f"{RED}[ERR] Empty target. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect a scan preset:")
        print("01) Quick Banner Check     (--batch --level=1 --risk=1 --banner)")
        print("02) Database Enumeration   (--batch --level=2 --risk=1 --dbs --current-user)")
        print("03) Deep Aggressive Audit  (--batch --level=5 --risk=3 --dbs --tables --random-agent)")
        print("04) Custom Parameters")
        mode = input(">> ").strip()

        preset_map = {"1": "quick", "01": "quick", "2": "enum", "02": "enum", "3": "deep", "03": "deep"}
        preset = preset_map.get(mode, "custom")

        technique = dbms = level = risk = ""
        if preset == "custom":
            technique = input("Techniques (letters from B,E,U,S,T,Q or Enter to skip) >> ").strip()
            dbms = input("Target DBMS (e.g. MySQL, PostgreSQL, SQLite, or Enter to skip) >> ").strip()
            level = input("Level (1-5, Enter for default) >> ").strip()
            risk = input("Risk (1-3, Enter for default) >> ").strip()

        tdir = self.installer.tool_dir("sqlmap")
        py = self.installer.tool_python("sqlmap")
        cmd = build_sqlmap_command(py, target, preset, technique, dbms, level, risk)
        self._execute(cmd, cwd=tdir, label="sqlmap")

    def run_pagodo(self) -> None:
        self.clear_fn()
        print("----- PAGODO (GOOGLE DORKS) LAUNCHER -----")
        domain = input("Target domain (e.g. example.com) >> ").strip()
        if not domain:
            print(f"{RED}[ERR] Empty domain. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect a preset:")
        print("01) Quick Reconnaissance (default dorks, max 10 results/dork)")
        print("02) Deep Scrape          (default dorks, max 50 results/dork + JSON save)")
        print("03) Custom Parameters")
        mode = input(">> ").strip()

        dorks_file = "dorks/all_google_dorks.txt"
        max_results = "10"
        output_file = ""
        urls_file = ""

        if mode in ("2", "02"):
            max_results = "50"
            output_file = f"{domain.replace('.', '_')}_pagodo.json"
        elif mode in ("3", "03"):
            dorks_file = input("Dorks file path [dorks/all_google_dorks.txt] >> ").strip() or dorks_file
            mr = input("Max results per dork [10] >> ").strip()
            if mr.isdigit() and int(mr) > 0:
                max_results = mr
            output_file = input("Save JSON output file (optional) >> ").strip()
            urls_file = input("Save URLs text file (optional) >> ").strip()

        tdir = self.installer.tool_dir("pagodo")
        py = self.installer.tool_python("pagodo")
        cmd = [py, "pagodo.py", "-d", domain, "-g", dorks_file, "-m", max_results]
        if output_file:
            cmd.extend(["-o", output_file])
        if urls_file:
            cmd.extend(["-s", urls_file])

        self._execute(cmd, cwd=tdir, label="pagodo")

    def run_emailall(self) -> None:
        self.clear_fn()
        print("----- EMAILALL OSINT LAUNCHER -----")
        domain = input("Target domain (e.g. example.com) >> ").strip()
        if not domain:
            print(f"{RED}[ERR] Empty domain. Aborting.{GREEN}")
            self._pause()
            return

        tdir = self.installer.tool_dir("EmailAll")
        py = self.installer.tool_python("EmailAll")
        cmd = [py, "emailall.py", "--domain", domain, "run"]
        self._execute(cmd, cwd=tdir, label="EmailAll")

    def run_ddos_ripper(self) -> None:
        self.clear_fn()
        print("----- DDOSRIPPER (AUTHORIZED LAB STRESS TEST) -----")
        target = input("Target host (IP or hostname) >> ").strip()
        if not target:
            print(f"{RED}[ERR] Empty target. Aborting.{GREEN}")
            self._pause()
            return

        port = input("Port [80] >> ").strip() or "80"
        if not (port.isdigit() and 1 <= int(port) <= 65535):
            print(f"{RED}[ERR] Invalid port '{port}'. Must be 1-65535.{GREEN}")
            self._pause()
            return

        turbo = input("Turbo threads [135] >> ").strip() or "135"
        if not (turbo.isdigit() and int(turbo) > 0):
            print(f"{RED}[ERR] Invalid turbo value '{turbo}'.{GREEN}")
            self._pause()
            return

        tdir = self.installer.tool_dir("DDoSRipper")
        py = self.installer.tool_python("DDoSRipper")
        cmd = [py, "DRipper.py", "-s", target, "-p", port, "-t", turbo]
        self._execute(cmd, cwd=tdir, label="DDoSRipper")

    def run_mac_changer(self) -> None:
        self.clear_fn()
        print("----- UNIVERSAL MAC SPOOFER -----")
        if not is_admin():
            print(f"{RED}[ERR] MAC spoofing requires Administrator / Root privileges.{GREEN}")
            self._pause()
            return

        current_os = platform.system()
        print(f"[*] Detected Host OS: {current_os}")

        if current_os == "Linux":
            iface = input("Interface name (e.g. eth0, wlan0) >> ").strip()
            if not validate_iface(iface):
                print(f"{RED}[ERR] Invalid interface name '{iface}'.{GREEN}")
                self._pause()
                return
            new_mac = input("New MAC address (XX:XX:XX:XX:XX:XX) >> ").strip().replace("-", ":")
            if not validate_mac(new_mac):
                print(f"{RED}[ERR] Invalid MAC format '{new_mac}'.{GREEN}")
                self._pause()
                return
            print(f"[+] Applying MAC {new_mac} on {iface} via iproute2...")
            subprocess.run(["ip", "link", "set", "dev", iface, "down"], check=False)
            subprocess.run(["ip", "link", "set", "dev", iface, "address", new_mac], check=False)
            subprocess.run(["ip", "link", "set", "dev", iface, "up"], check=False)
        elif current_os == "Windows":
            print("1) Ethernet\n2) Wi-Fi")
            conn = "Ethernet" if input("Select adapter >> ").strip() == "1" else "Wi-Fi"
            new_mac = input("New MAC address (XX-XX-XX-XX-XX-XX) >> ").strip().replace(":", "-")
            if not validate_mac(new_mac):
                print(f"{RED}[ERR] Invalid MAC format '{new_mac}'.{GREEN}")
                self._pause()
                return
            subprocess.run(["netsh", "interface", "set", "interface", conn, "admin=disable"], check=False)
            subprocess.run(["netsh", "interface", "set", "interface", conn, f"newmac={new_mac}"], check=False)
            subprocess.run(["netsh", "interface", "set", "interface", conn, "admin=enable"], check=False)
        else:
            print(f"{YELLOW}[ERR] MAC spoofing is not implemented for {current_os}.{GREEN}")

        self._pause()

    def display_mac_addresses(self) -> None:
        self.clear_fn()
        current_os = platform.system()
        print(f"[*] Network interfaces ({current_os}):\n")
        if current_os == "Windows":
            subprocess.run(["getmac", "/v"], check=False)
        elif current_os == "Linux":
            subprocess.run(["ip", "link"], check=False)
        elif current_os == "Darwin":
            subprocess.run(["ifconfig"], check=False)
        self._pause()

    def dispatch(self, tool_name: str) -> None:
        custom_map: dict[str, Callable[[], None]] = {
            "sqlmap": self.run_sqlmap,
            "pagodo": self.run_pagodo,
            "EmailAll": self.run_emailall,
            "DDoSRipper": self.run_ddos_ripper,
            "MAC_changer": self.run_mac_changer,
        }
        runner = custom_map.get(tool_name)
        if runner:
            runner()
        else:
            self.run_generic(tool_name)
