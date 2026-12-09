"""Persistent configuration and cross-platform host utilities."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
DIM = "\033[2m"
RESET = "\033[0m"


def default_base_dir() -> Path:
    if sys.platform == "win32":
        home = Path(os.getenv("USERPROFILE") or Path.home())
        return home / "CLItool"
    return Path.home() / ".CLItool"


class ToolkitConfig:
    """Loads and persists user preferences in <base_dir>/config.json."""

    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or default_base_dir()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.base_path: Path = self.config_dir
        self.confirm_before_run: bool = True
        self.load()

    def load(self) -> None:
        if not self.config_file.exists():
            self.save()
            return
        try:
            data = json.loads(self.config_file.read_text(encoding="utf-8"))
            if isinstance(data.get("base_path"), str) and data["base_path"].strip():
                self.base_path = Path(data["base_path"]).expanduser()
                self.base_path.mkdir(parents=True, exist_ok=True)
            if isinstance(data.get("confirm_before_run"), bool):
                self.confirm_before_run = data["confirm_before_run"]
        except (OSError, json.JSONDecodeError):
            pass

    def save(self) -> None:
        payload = {
            "base_path": str(self.base_path),
            "confirm_before_run": self.confirm_before_run,
        }
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            self.config_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass


def clear_terminal() -> None:
    if platform.system() == "Windows":
        subprocess.run(["cmd", "/c", "cls"], check=False)
    else:
        print("\033[2J\033[H", end="", flush=True)


def get_python_executable() -> str:
    if sys.executable:
        return sys.executable
    for candidate in ("python3", "py", "python"):
        found = shutil.which(candidate)
        if found:
            return found
    raise RuntimeError("Python 3.10+ interpreter not found in PATH.")


def is_admin() -> bool:
    try:
        if platform.system() == "Windows":
            import ctypes  # type: ignore[import-not-found]
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception:
        return False
