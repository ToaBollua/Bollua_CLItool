#!/usr/bin/env python3
"""Bollua_CLItool — Menu-driven preset launcher for Pentesting, OSINT & Utility CLIs.

Educational and authorized lab purposes only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import banner
from core.catalog import TOOL_CATALOG, tools_by_category
from core.config import CYAN, GREEN, RED, RESET, YELLOW, ToolkitConfig, clear_terminal
from core.installer import ToolInstaller
from runners.tools import ToolRunner

__author__ = "Bollua // GlitchPoint Studios"
__version__ = "2.1.0"


class CLITool:
    def __init__(self) -> None:
        self.config = ToolkitConfig()
        self.installer = ToolInstaller(self.config)
        self.runner = ToolRunner(self.config, self.installer, self.clean_screen)
        if not self.installer.ensure_git():
            sys.exit(1)

    def clean_screen(self) -> None:
        clear_terminal()
        banner.show_random_banner()
        print(GREEN, end="")

    def handle_tool(self, tool_name: str) -> None:
        if not self.installer.is_installed(tool_name):
            if not self.installer.install(tool_name):
                input("\n[!] Press Enter to continue...")
                return

        spec = TOOL_CATALOG[tool_name]
        if spec.install_mode in ("builtin", "host"):
            self.runner.dispatch(tool_name)
            return

        choice = input(f"\nRun {tool_name} now? (Y/n) >> ").strip().lower()
        if choice != "n":
            self.runner.dispatch(tool_name)

    def category_menu(self, title: str, category: str) -> None:
        tools = tools_by_category(category)
        while True:
            self.clean_screen()
            print(f"----- {title} -----")
            for idx, spec in enumerate(tools, start=1):
                if spec.install_mode == "builtin":
                    badge = f"{CYAN}[BUILT-IN]{GREEN}"
                elif self.installer.is_installed(spec.name):
                    badge = f"{CYAN}[READY]{GREEN}   "
                else:
                    badge = f"{YELLOW}[INSTALL]{GREEN} "
                print(f"{idx:02d}) {spec.name:<12} {badge} - {spec.description}")
            print("00) Back to Root Terminal")

            opt = input(">> ").strip()
            if opt in ("0", "00", "back", "b"):
                break
            if opt.isdigit() and 1 <= int(opt) <= len(tools):
                self.handle_tool(tools[int(opt) - 1].name)
            else:
                input("[!] Invalid selection. Press Enter...")

    def change_default_directory(self) -> None:
        self.clean_screen()
        print(f"[*] Current Clone Directory: {self.config.base_path}")
        raw = input("Enter new path for cloned tools (or Enter to cancel) >> ").strip()
        if not raw:
            return
        new_dir = Path(raw).expanduser().resolve()
        if not new_dir.exists():
            if input(f"[?] '{new_dir}' does not exist. Create it? (Y/N) >> ").strip().lower() != "y":
                print("[-] Cancelled.")
                input("\n[!] Press Enter to return...")
                return
            try:
                new_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                print(f"{RED}[ERR] Failed to create directory: {exc}{GREEN}")
                input("\n[!] Press Enter to return...")
                return

        self.config.base_path = new_dir
        self.config.save()
        print(f"[+] Clone directory updated and saved: {self.config.base_path}")
        input("\n[!] Press Enter to return...")

    def uninstall_menu(self) -> None:
        self.clean_screen()
        installed = [
            name for name, spec in TOOL_CATALOG.items()
            if spec.install_mode in ("git", "pip") and self.installer.tool_dir(name).exists()
        ]
        if not installed:
            print(f"{YELLOW}[!] No local tools installed in {self.config.base_path}.{GREEN}")
            input("\n[!] Press Enter to return...")
            return

        print("----- UNINSTALL TOOL -----")
        for idx, name in enumerate(installed, start=1):
            print(f"{idx:02d}) {name}")
        print("00) Cancel")
        opt = input(">> ").strip()
        if opt.isdigit() and 1 <= int(opt) <= len(installed):
            target = installed[int(opt) - 1]
            if input(f"{YELLOW}[?] Remove {target}? (Y/N) >> {GREEN}").strip().lower() == "y":
                self.installer.uninstall(target)
        input("\n[!] Press Enter to return...")

    def settings_menu(self) -> None:
        while True:
            self.clean_screen()
            preview_state = "ON" if self.config.confirm_before_run else "OFF"
            print("----- SYSTEM SETTINGS -----")
            print(f"01) Change Tools Directory        ({self.config.base_path})")
            print("02) Display Interface MAC Addresses")
            print("03) Update All Installed Tools    (git pull / pip -U)")
            print("04) Uninstall an Installed Tool")
            print(f"05) Command Preview Confirmation  [{preview_state}]")
            print("00) Back to Root Terminal")

            opt = input(">> ").strip()
            if opt in ("1", "01"):
                self.change_default_directory()
            elif opt in ("2", "02"):
                self.runner.display_mac_addresses()
            elif opt in ("3", "03"):
                self.clean_screen()
                self.installer.update_all()
                input("\n[!] Press Enter to return...")
            elif opt in ("4", "04"):
                self.uninstall_menu()
            elif opt in ("5", "05"):
                self.config.confirm_before_run = not self.config.confirm_before_run
                self.config.save()
            elif opt in ("0", "00", "back", "b"):
                break
            else:
                input("[!] Invalid selection. Press Enter...")

    def menu(self) -> None:
        while True:
            self.clean_screen()
            print(f"----- ROOT TERMINAL (v{__version__}) -----")
            print("01) Pentesting & Recon Subsystem")
            print("02) OSINT & Intelligence Subsystem")
            print("03) Network & Media Utilities")
            print("99) System Settings")
            print("00) Exit")

            opt = input(">> ").strip()
            if opt in ("1", "01"):
                self.category_menu("PENTEST & RECON SUBSYSTEM", "pentest")
            elif opt in ("2", "02"):
                self.category_menu("OSINT & INTELLIGENCE SUBSYSTEM", "osint")
            elif opt in ("3", "03"):
                self.category_menu("NETWORK & MEDIA UTILITIES", "utility")
            elif opt == "99":
                self.settings_menu()
            elif opt in ("0", "00", "exit", "q"):
                clear_terminal()
                print(f"{GREEN}[SYS] Disconnecting modules. Session closed.{RESET}")
                sys.exit(0)
            else:
                input("[!] Command unrecognized. Press Enter...")


# Backward-compatible alias
clitool = CLITool


if __name__ == "__main__":
    try:
        app = CLITool()
        app.menu()
    except KeyboardInterrupt:
        clear_terminal()
        print(f"\n{RED}[SYS_FAULT] KeyboardInterrupt detected. Shutting down...{RESET}")
        sys.exit(0)
