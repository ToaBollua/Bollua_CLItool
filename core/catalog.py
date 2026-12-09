"""Declarative catalog of supported GitHub CLI tools and categories."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    url: str
    branch: str
    category: str
    description: str
    entrypoint: str = "script.py"
    extra_pip: tuple[str, ...] = ()
    host_only: bool = False


TOOL_CATALOG: dict[str, ToolSpec] = {
    "sqlmap": ToolSpec(
        name="sqlmap",
        url="https://github.com/sqlmapproject/sqlmap.git",
        branch="master",
        category="pentest",
        description="Automated SQL injection & database takeover tool",
        entrypoint="sqlmap.py",
    ),
    "pagodo": ToolSpec(
        name="pagodo",
        url="https://github.com/opsdisk/pagodo.git",
        branch="master",
        category="pentest",
        description="Passive Google Dork automation & OSINT scanner",
        entrypoint="pagodo.py",
    ),
    "EmailAll": ToolSpec(
        name="EmailAll",
        url="https://github.com/Taonn/EmailAll.git",
        branch="master",
        category="pentest",
        description="Domain email discovery & OSINT collector",
        entrypoint="emailall.py",
        extra_pip=("fire", "loguru", "prettytable", "fake-useragent", "lxml"),
    ),
    "MAC_changer": ToolSpec(
        name="MAC_changer",
        url="https://github.com/EngineerRancho/MAC_changer.git",
        branch="master",
        category="pentest",
        description="Cross-platform MAC address spoofer (built-in host runner)",
        host_only=True,
    ),
    "DDoSRipper": ToolSpec(
        name="DDoSRipper",
        url="https://github.com/palahsu/DDoS-Ripper.git",
        branch="master",
        category="pentest",
        description="Network stress tester (authorized lab targets only)",
        entrypoint="DRipper.py",
    ),
    "calculator": ToolSpec(
        name="calculator",
        url="https://github.com/ToaBollua/tools4toolkit.git",
        branch="calculator",
        category="calculation",
        description="Interactive CLI calculator",
    ),
    "IMC": ToolSpec(
        name="IMC",
        url="https://github.com/ToaBollua/tools4toolkit.git",
        branch="IMC",
        category="calculation",
        description="Body Mass Index (BMI) calculator",
    ),
    "watch": ToolSpec(
        name="watch",
        url="https://github.com/ToaBollua/tools4toolkit.git",
        branch="time",
        category="calculation",
        description="Live terminal clock widget",
    ),
    "QRcode": ToolSpec(
        name="QRcode",
        url="https://github.com/ToaBollua/tools4toolkit.git",
        branch="qrcode",
        category="utility",
        description="QR code generator",
    ),
    "barcode": ToolSpec(
        name="barcode",
        url="https://github.com/ToaBollua/tools4toolkit.git",
        branch="barcode",
        category="utility",
        description="Barcode sequence generator",
    ),
}


def tools_by_category(category: str) -> list[ToolSpec]:
    return [spec for spec in TOOL_CATALOG.values() if spec.category == category]
