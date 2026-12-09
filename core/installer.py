"""Tool installation, PEP 668-safe per-tool virtualenvs, updates, and cleanup."""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

from .catalog import TOOL_CATALOG, ToolSpec
from .config import GREEN, RED, YELLOW, ToolkitConfig, get_python_executable


class ToolInstaller:
    def __init__(self, config: ToolkitConfig) -> None:
        self.config = config
        self.host_python = get_python_executable()

    def ensure_git(self) -> bool:
        if shutil.which("git") is not None:
            return True

        choice = input(f"{YELLOW}[?] 'git' is not installed. Install it now? (Y/N) >> {GREEN}").strip().lower()
        if choice != "y":
            print(f"{RED}[!] Git is required to clone tools. Exiting.{GREEN}")
            return False

        system = platform.system()
        cmd: list[str] | None = None
        if system == "Windows":
            cmd = ["winget", "install", "--accept-source-agreements", "--accept-package-agreements", "Git.Git"]
        elif system == "Darwin":
            cmd = ["brew", "install", "git"]
        elif shutil.which("pacman"):
            cmd = ["sudo", "pacman", "-S", "--noconfirm", "git"]
        elif shutil.which("apt-get"):
            cmd = ["sudo", "apt-get", "install", "-y", "git"]
        elif shutil.which("dnf"):
            cmd = ["sudo", "dnf", "install", "-y", "git"]

        if not cmd:
            print(f"{RED}[ERR] Could not detect a supported package manager.{GREEN}")
            return False

        res = subprocess.run(cmd, check=False)
        return res.returncode == 0 and shutil.which("git") is not None

    def tool_dir(self, tool_name: str) -> Path:
        return self.config.base_path / tool_name

    def is_installed(self, tool_name: str) -> bool:
        spec = TOOL_CATALOG.get(tool_name)
        if spec and spec.host_only:
            return True
        return self.tool_dir(tool_name).exists()

    def tool_python(self, tool_name: str) -> str:
        """Return the tool's isolated venv python if present, else host python."""
        tdir = self.tool_dir(tool_name)
        if sys.platform == "win32":
            venv_py = tdir / ".venv" / "Scripts" / "python.exe"
        else:
            venv_py = tdir / ".venv" / "bin" / "python"
        return str(venv_py) if venv_py.exists() else self.host_python

    def _ensure_venv(self, tool_path: Path) -> str:
        venv_dir = tool_path / ".venv"
        if sys.platform == "win32":
            venv_py = venv_dir / "Scripts" / "python.exe"
        else:
            venv_py = venv_dir / "bin" / "python"

        if not venv_py.exists():
            print(f"[*] Creating isolated virtualenv in {venv_dir}...")
            res = subprocess.run([self.host_python, "-m", "venv", str(venv_dir)], check=False)
            if res.returncode != 0 or not venv_py.exists():
                print(f"{YELLOW}[WARN] Could not create venv; falling back to host Python.{GREEN}")
                return self.host_python
        return str(venv_py)

    def install(self, tool_name: str) -> bool:
        spec: ToolSpec | None = TOOL_CATALOG.get(tool_name)
        if not spec:
            print(f"{RED}[ERR] Tool '{tool_name}' is not registered in the catalog.{GREEN}")
            return False
        if spec.host_only:
            return True

        dest = self.tool_dir(tool_name)
        if dest.exists():
            print(f"[+] {tool_name} is already installed at {dest}")
            return True

        print(f"===== Installing {tool_name} =====")
        cmd = ["git", "clone", "--depth", "1"]
        if spec.branch and spec.branch != "master":
            cmd.extend(["-b", spec.branch])
        cmd.extend([spec.url, str(dest)])

        res = subprocess.run(cmd, check=False)
        if res.returncode != 0:
            print(f"{RED}[ERR] Failed to clone {tool_name} from {spec.url}{GREEN}")
            return False

        req_file = dest / "requirements.txt"
        needs_pip = req_file.exists() or bool(spec.extra_pip)
        if needs_pip:
            py = self._ensure_venv(dest)
            if req_file.exists():
                print(f"[*] Installing requirements.txt for {tool_name}...")
                subprocess.run([py, "-m", "pip", "install", "-r", str(req_file)], check=False)
            if spec.extra_pip:
                print(f"[*] Installing extra dependencies for {tool_name}: {', '.join(spec.extra_pip)}")
                subprocess.run([py, "-m", "pip", "install", *spec.extra_pip], check=False)

        print(f"[+] {tool_name} installed successfully.")
        return True

    def update_all(self) -> None:
        updated = 0
        for name, spec in TOOL_CATALOG.items():
            if spec.host_only:
                continue
            tdir = self.tool_dir(name)
            if (tdir / ".git").exists():
                print(f"[*] Updating {name}...")
                subprocess.run(["git", "-C", str(tdir), "pull", "--ff-only"], check=False)
                updated += 1
        if updated == 0:
            print(f"{YELLOW}[!] No installed git tools found in {self.config.base_path}.{GREEN}")

    def uninstall(self, tool_name: str) -> bool:
        tdir = self.tool_dir(tool_name)
        if not tdir.exists():
            print(f"{YELLOW}[!] {tool_name} is not installed.{GREEN}")
            return False
        shutil.rmtree(tdir)
        print(f"[+] Removed {tool_name} ({tdir}).")
        return True
