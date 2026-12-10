"""Declarative catalog of supported Pentest, OSINT, and Utility CLI tools."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    category: str
    description: str
    install_mode: str  # "git" | "pip" | "host" | "builtin"
    url: str = ""
    branch: str = "master"
    entrypoint: str = "script.py"
    pip_package: str = ""
    bin_name: str = ""
    extra_pip: tuple[str, ...] = ()


TOOL_CATALOG: dict[str, ToolSpec] = {
    # --- Pentesting & Recon ---
    "nmap": ToolSpec(
        name="nmap",
        category="pentest",
        description="Network discovery & port/service scanner (host binary)",
        install_mode="host",
        bin_name="nmap",
    ),
    "sqlmap": ToolSpec(
        name="sqlmap",
        category="pentest",
        description="Automated SQL injection & database takeover tool",
        install_mode="git",
        url="https://github.com/sqlmapproject/sqlmap.git",
        branch="master",
        entrypoint="sqlmap.py",
    ),
    "Sublist3r": ToolSpec(
        name="Sublist3r",
        category="pentest",
        description="Fast subdomain enumeration using OSINT sources",
        install_mode="git",
        url="https://github.com/aboul3la/Sublist3r.git",
        branch="master",
        entrypoint="sublist3r.py",
    ),
    "MAC_changer": ToolSpec(
        name="MAC_changer",
        category="pentest",
        description="Cross-platform MAC address spoofer (built-in)",
        install_mode="builtin",
    ),
    "DDoSRipper": ToolSpec(
        name="DDoSRipper",
        category="pentest",
        description="Network stress tester (authorized lab targets only)",
        install_mode="git",
        url="https://github.com/palahsu/DDoS-Ripper.git",
        branch="main",
        entrypoint="DRipper.py",
    ),
    # --- OSINT & Intelligence ---
    "sherlock": ToolSpec(
        name="sherlock",
        category="osint",
        description="Hunt usernames across 400+ social networks",
        install_mode="pip",
        pip_package="sherlock-project",
        bin_name="sherlock",
    ),
    "holehe": ToolSpec(
        name="holehe",
        category="osint",
        description="Check email registration across 120+ platforms",
        install_mode="pip",
        pip_package="holehe",
        bin_name="holehe",
    ),
    "EmailAll": ToolSpec(
        name="EmailAll",
        category="osint",
        description="Domain email discovery & OSINT collector",
        install_mode="git",
        url="https://github.com/Taonn/EmailAll.git",
        branch="master",
        entrypoint="emailall.py",
        extra_pip=("fire", "loguru", "prettytable", "fake-useragent", "lxml"),
    ),
    "pagodo": ToolSpec(
        name="pagodo",
        category="osint",
        description="Passive Google Dork automation & OSINT scanner",
        install_mode="git",
        url="https://github.com/opsdisk/pagodo.git",
        branch="master",
        entrypoint="pagodo.py",
    ),
    # --- Network & Media Utilities ---
    "yt-dlp": ToolSpec(
        name="yt-dlp",
        category="utility",
        description="Video & audio downloader with MP4/MP3 presets",
        install_mode="host",
        pip_package="yt-dlp",
        bin_name="yt-dlp",
    ),
    "http_audit": ToolSpec(
        name="http_audit",
        category="utility",
        description="Instant DNS + HTTP security headers & server fingerprint audit",
        install_mode="builtin",
    ),
    "port_probe": ToolSpec(
        name="port_probe",
        category="utility",
        description="Fast built-in concurrent TCP port scanner (zero external deps)",
        install_mode="builtin",
    ),
}


def tools_by_category(category: str) -> list[ToolSpec]:
    return [spec for spec in TOOL_CATALOG.values() if spec.category == category]
