"""Preset-driven interactive runners with safe command building and validation."""

from __future__ import annotations

import concurrent.futures
import platform
import re
import shlex
import socket
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

from core.catalog import TOOL_CATALOG
from core.config import CYAN, GREEN, RED, YELLOW, ToolkitConfig, is_admin
from core.installer import ToolInstaller

MAC_REGEX = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
IFACE_REGEX = re.compile(r"^[a-zA-Z0-9_.:-]{1,32}$")
SQLMAP_TECHNIQUES = set("BEUSTQ")

SECURITY_HEADERS = (
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
)

TOP_PORTS = (21, 22, 23, 25, 53, 80, 110, 139, 143, 443, 445, 3000, 3306, 3389, 5432, 6379, 8000, 8080, 8443, 9090)
WEB_PORTS = (80, 443, 3000, 3001, 5000, 8000, 8080, 8443, 8888, 9000)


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


def build_nmap_command(nmap_bin: str, target: str, preset: str = "quick", extra_ports: str = "") -> list[str]:
    target = target.strip()
    if preset == "service":
        return [nmap_bin, "-sV", "-sC", "-T4", target]
    if preset == "stealth":
        return [nmap_bin, "-sS", "-T4", "--top-ports", "1000", target]
    if preset == "full":
        return [nmap_bin, "-p-", "-T4", "-sV", target]
    if preset == "custom" and extra_ports.strip():
        return [nmap_bin, "-p", extra_ports.strip(), "-sV", target]
    return [nmap_bin, "-F", "-T4", target]


def build_sherlock_command(sherlock_bin: str, username: str, preset: str = "fast") -> list[str]:
    user = username.strip()
    if preset == "save":
        return [sherlock_bin, user, "--print-found", "--timeout", "15", "--output", f"{user}_osint.txt"]
    if preset == "nsfw":
        return [sherlock_bin, user, "--print-found", "--nsfw", "--timeout", "10"]
    return [sherlock_bin, user, "--print-found", "--timeout", "10"]


def build_holehe_command(holehe_bin: str, email: str, only_used: bool = True) -> list[str]:
    cmd = [holehe_bin, email.strip()]
    if only_used:
        cmd.append("--only-used")
    return cmd


def build_ytdlp_command(ytdlp_bin: str, url: str, preset: str = "best_mp4") -> list[str]:
    target = url.strip()
    if preset == "mp3":
        return [ytdlp_bin, "-x", "--audio-format", "mp3", "--audio-quality", "0", target]
    if preset == "1080p":
        return [ytdlp_bin, "-f", "bestvideo[height<=1080]+bestaudio/best[height<=1080]", "--merge-output-format", "mp4", target]
    if preset == "playlist_mp3":
        return [ytdlp_bin, "--yes-playlist", "-x", "--audio-format", "mp3", "-o", "%(playlist_index)s - %(title)s.%(ext)s", target]
    return [ytdlp_bin, "-f", "bestvideo+bestaudio/best", "--merge-output-format", "mp4", target]


def audit_http_target(raw_url: str, timeout: float = 8.0) -> dict[str, object]:
    """Pure-Python DNS + HTTP security header audit."""
    url = raw_url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or ""
    ips: list[str] = []
    try:
        ips = sorted({info[4][0] for info in socket.getaddrinfo(host, None)})
    except socket.gaierror:
        ips = []

    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Bollua-CLItool/2.1"})
    status = 0
    headers: dict[str, str] = {}
    final_url = url
    error_msg = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            final_url = resp.geturl()
            headers = dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        status = err.code
        headers = dict(err.headers.items()) if err.headers else {}
    except Exception as exc:
        error_msg = str(exc)

    lower_map = {k.lower(): v for k, v in headers.items()}
    present = {h: lower_map[h.lower()] for h in SECURITY_HEADERS if h.lower() in lower_map}
    missing = [h for h in SECURITY_HEADERS if h.lower() not in lower_map]

    return {
        "url": final_url,
        "host": host,
        "ips": ips,
        "status": status,
        "server": lower_map.get("server", ""),
        "powered_by": lower_map.get("x-powered-by", ""),
        "present_headers": present,
        "missing_headers": missing,
        "error": error_msg,
    }


def scan_tcp_ports(host: str, ports: list[int], timeout: float = 0.5) -> list[int]:
    """Concurrent pure-Python TCP connect probe."""
    open_ports: list[int] = []

    def _probe(port: int) -> int | None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            return port if sock.connect_ex((host, port)) == 0 else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(64, max(1, len(ports)))) as pool:
        for res in pool.map(_probe, ports):
            if res is not None:
                open_ports.append(res)

    return sorted(open_ports)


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

    def run_nmap(self) -> None:
        self.clear_fn()
        nmap_bin = self.installer.resolve_binary("nmap")
        if not nmap_bin:
            print(f"{RED}[ERR] nmap binary not found in PATH.{GREEN}")
            self._pause()
            return

        print("----- NMAP PRESET LAUNCHER -----")
        target = input("Target host / IP / CIDR (e.g. 127.0.0.1 or scanme.nmap.org) >> ").strip()
        if not target:
            print(f"{RED}[ERR] Empty target. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect scan preset:")
        print("01) Quick Fast Scan        (-F -T4)")
        print("02) Service & Scripts      (-sV -sC -T4)")
        print("03) Stealth SYN Top-1000   (-sS -T4 --top-ports 1000, root)")
        print("04) Full All-Ports + Ver   (-p- -T4 -sV)")
        print("05) Custom Port Range      (-p <ports> -sV)")
        mode = input(">> ").strip()

        preset_map = {"1": "quick", "01": "quick", "2": "service", "02": "service", "3": "stealth", "03": "stealth", "4": "full", "04": "full", "5": "custom", "05": "custom"}
        preset = preset_map.get(mode, "quick")
        extra_ports = ""
        if preset == "custom":
            extra_ports = input("Ports (e.g. 22,80,443 or 1-1024) >> ").strip()

        cmd = build_nmap_command(nmap_bin, target, preset, extra_ports)
        if preset == "stealth" and not is_admin() and platform.system() != "Windows":
            cmd = ["sudo", *cmd]
        self._execute(cmd, label="nmap")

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

    def run_sublist3r(self) -> None:
        self.clear_fn()
        print("----- SUBLIST3R SUBDOMAIN ENUMERATOR -----")
        domain = input("Target domain (e.g. example.com) >> ").strip()
        if not domain:
            print(f"{RED}[ERR] Empty domain. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect a preset:")
        print("01) Standard Passive Enum")
        print("02) Fast Multi-Threaded (40 threads) + Save TXT")
        print("03) Verbose + Common Web Ports (80,443)")
        mode = input(">> ").strip()

        tdir = self.installer.tool_dir("Sublist3r")
        py = self.installer.tool_python("Sublist3r")
        cmd = [py, "sublist3r.py", "-d", domain]
        if mode in ("2", "02"):
            cmd.extend(["-t", "40", "-o", f"{domain.replace('.', '_')}_subdomains.txt"])
        elif mode in ("3", "03"):
            cmd.extend(["-v", "-p", "80,443"])

        self._execute(cmd, cwd=tdir, label="Sublist3r")

    def run_sherlock(self) -> None:
        self.clear_fn()
        bin_path = self.installer.resolve_binary("sherlock")
        if not bin_path:
            print(f"{RED}[ERR] sherlock binary not found.{GREEN}")
            self._pause()
            return

        print("----- SHERLOCK USERNAME OSINT -----")
        username = input("Target username >> ").strip()
        if not username:
            print(f"{RED}[ERR] Empty username. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect a preset:")
        print("01) Fast Found-Only (--print-found --timeout 10)")
        print("02) Found-Only + Save TXT report")
        print("03) Include NSFW sites")
        mode = input(">> ").strip()
        preset = {"2": "save", "02": "save", "3": "nsfw", "03": "nsfw"}.get(mode, "fast")

        self._execute(build_sherlock_command(bin_path, username, preset), label="sherlock")

    def run_holehe(self) -> None:
        self.clear_fn()
        bin_path = self.installer.resolve_binary("holehe")
        if not bin_path:
            print(f"{RED}[ERR] holehe binary not found.{GREEN}")
            self._pause()
            return

        print("----- HOLEHE EMAIL OSINT -----")
        email = input("Target email address >> ").strip()
        if not email or "@" not in email:
            print(f"{RED}[ERR] Invalid email address. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect a preset:")
        print("01) Registered Accounts Only (--only-used)")
        print("02) Full Verbose Check (all platforms)")
        mode = input(">> ").strip()
        only_used = mode not in ("2", "02")

        self._execute(build_holehe_command(bin_path, email, only_used=only_used), label="holehe")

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

    def run_ytdlp(self) -> None:
        self.clear_fn()
        bin_path = self.installer.resolve_binary("yt-dlp")
        if not bin_path:
            print(f"{RED}[ERR] yt-dlp binary not found.{GREEN}")
            self._pause()
            return

        print("----- YT-DLP MEDIA PRESET LAUNCHER -----")
        url = input("Video or Playlist URL >> ").strip()
        if not url:
            print(f"{RED}[ERR] Empty URL. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect download preset:")
        print("01) Best Quality MP4")
        print("02) Audio Only (MP3, max quality)")
        print("03) 1080p Max MP4")
        print("04) Entire Playlist -> MP3")
        mode = input(">> ").strip()
        preset = {"2": "mp3", "02": "mp3", "3": "1080p", "03": "1080p", "4": "playlist_mp3", "04": "playlist_mp3"}.get(mode, "best_mp4")

        self._execute(build_ytdlp_command(bin_path, url, preset), label="yt-dlp")

    def run_http_audit(self) -> None:
        self.clear_fn()
        print("----- BUILT-IN DNS & HTTP SECURITY HEADER AUDIT -----")
        target = input("Target URL or domain (e.g. https://example.com) >> ").strip()
        if not target:
            print(f"{RED}[ERR] Empty target. Aborting.{GREEN}")
            self._pause()
            return

        print(f"\n[*] Probing {target}...")
        report = audit_http_target(target)
        print(f"\n{CYAN}Host:{GREEN}       {report['host']}")
        print(f"{CYAN}DNS IPs:{GREEN}    {', '.join(report['ips']) or 'Unresolved'}")
        print(f"{CYAN}Final URL:{GREEN}  {report['url']}")
        print(f"{CYAN}HTTP Code:{GREEN}  {report['status']}")
        if report["server"]:
            print(f"{YELLOW}Server:{GREEN}     {report['server']}")
        if report["powered_by"]:
            print(f"{YELLOW}Powered-By:{GREEN} {report['powered_by']} (consider hiding)")
        if report["error"]:
            print(f"{RED}[ERR] {report['error']}{GREEN}")

        present = report["present_headers"]
        missing = report["missing_headers"]
        print(f"\n[+] Present Security Headers ({len(present)}/{len(SECURITY_HEADERS)}):")
        for k, v in present.items():
            print(f"    OK   {k}: {v[:90]}")
        if missing:
            print(f"\n{YELLOW}[-] Missing Security Headers ({len(missing)}):{GREEN}")
            for h in missing:
                print(f"    MISS {h}")
        self._pause()

    def run_port_probe(self) -> None:
        self.clear_fn()
        print("----- BUILT-IN CONCURRENT TCP PORT PROBE -----")
        host = input("Target host or IP (e.g. 127.0.0.1) >> ").strip()
        if not host:
            print(f"{RED}[ERR] Empty host. Aborting.{GREEN}")
            self._pause()
            return

        print("\nSelect port preset:")
        print("01) Top 20 Common Ports")
        print("02) Common Web / Dev Ports (80, 443, 3000, 8000, 8080...)")
        print("03) Custom Range (e.g. 1-1024)")
        mode = input(">> ").strip()

        ports: list[int] = list(TOP_PORTS)
        if mode in ("2", "02"):
            ports = list(WEB_PORTS)
        elif mode in ("3", "03"):
            raw = input("Range start-end (e.g. 1-1024) >> ").strip()
            if "-" in raw:
                a, b = raw.split("-", 1)
                if a.isdigit() and b.isdigit() and 1 <= int(a) <= int(b) <= 65535:
                    ports = list(range(int(a), int(b) + 1))

        print(f"\n[*] Scanning {len(ports)} TCP ports on {host}...")
        open_ports = scan_tcp_ports(host, ports)
        if open_ports:
            print(f"\n{CYAN}[+] Open TCP Ports ({len(open_ports)}):{GREEN} {', '.join(map(str, open_ports))}")
        else:
            print(f"\n{YELLOW}[-] No open TCP ports found in selected preset.{GREEN}")
        self._pause()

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
        runners: dict[str, Callable[[], None]] = {
            "nmap": self.run_nmap,
            "sqlmap": self.run_sqlmap,
            "Sublist3r": self.run_sublist3r,
            "MAC_changer": self.run_mac_changer,
            "DDoSRipper": self.run_ddos_ripper,
            "sherlock": self.run_sherlock,
            "holehe": self.run_holehe,
            "EmailAll": self.run_emailall,
            "pagodo": self.run_pagodo,
            "yt-dlp": self.run_ytdlp,
            "http_audit": self.run_http_audit,
            "port_probe": self.run_port_probe,
        }
        fn = runners.get(tool_name)
        if fn:
            fn()
        else:
            spec = TOOL_CATALOG[tool_name]
            tdir = self.installer.tool_dir(tool_name)
            script = tdir / spec.entrypoint
            self._execute([self.installer.tool_python(tool_name), str(script)], cwd=tdir, label=tool_name)
