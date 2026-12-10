"""Unit & live smoke tests for Bollua_CLItool v2.1."""

import http.server
import socketserver
import tempfile
import threading
import unittest
from pathlib import Path

import banner
from core.catalog import TOOL_CATALOG, tools_by_category
from core.config import ToolkitConfig
from runners.tools import (
    audit_http_target,
    build_holehe_command,
    build_nmap_command,
    build_sherlock_command,
    build_sqlmap_command,
    build_ytdlp_command,
    scan_tcp_ports,
    validate_iface,
    validate_mac,
)


class _DummyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format: str, *args: object) -> None:
        pass


class TestBolluaCLITool(unittest.TestCase):
    def test_catalog_clean_and_populated(self) -> None:
        self.assertGreaterEqual(len(tools_by_category("pentest")), 5)
        self.assertGreaterEqual(len(tools_by_category("osint")), 4)
        self.assertGreaterEqual(len(tools_by_category("utility")), 3)
        for removed in ("calculator", "IMC", "watch", "QRcode", "barcode"):
            self.assertNotIn(removed, TOOL_CATALOG)

    def test_sqlmap_presets_use_valid_long_flags(self) -> None:
        quick = build_sqlmap_command("python3", "http://127.0.0.1/test?id=1", preset="quick")
        self.assertIn("--batch", quick)
        self.assertIn("--level=1", quick)
        self.assertIn("--risk=1", quick)
        self.assertIn("--banner", quick)

        custom = build_sqlmap_command(
            "python3",
            "http://127.0.0.1/test?id=1",
            preset="custom",
            technique="bu!@#",
            dbms="PostgreSQL",
            level="4",
            risk="2",
        )
        self.assertIn("--technique=BU", custom)
        self.assertIn("--dbms=PostgreSQL", custom)
        self.assertIn("--level=4", custom)
        self.assertIn("--risk=2", custom)
        self.assertNotIn("-d", custom)
        self.assertNotIn("-l", custom)
        self.assertNotIn("-risk", custom)

    def test_new_tool_command_builders(self) -> None:
        self.assertEqual(build_nmap_command("nmap", "127.0.0.1", "service"), ["nmap", "-sV", "-sC", "-T4", "127.0.0.1"])
        self.assertIn("--print-found", build_sherlock_command("sherlock", "bollua", "fast"))
        self.assertEqual(build_holehe_command("holehe", "a@b.com", True), ["holehe", "a@b.com", "--only-used"])
        self.assertIn("--audio-format", build_ytdlp_command("yt-dlp", "https://youtu.be/abc", "mp3"))

    def test_live_http_audit_and_port_probe_against_ephemeral_server(self) -> None:
        with socketserver.TCPServer(("127.0.0.1", 0), _DummyHandler) as srv:
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                open_ports = scan_tcp_ports("127.0.0.1", [port], timeout=1.0)
                self.assertEqual(open_ports, [port])

                report = audit_http_target(f"http://127.0.0.1:{port}/", timeout=3.0)
                self.assertEqual(report["status"], 200)
                self.assertIn("Strict-Transport-Security", report["present_headers"])
                self.assertIn("Content-Security-Policy", report["missing_headers"])
            finally:
                srv.shutdown()

    def test_mac_and_iface_validators(self) -> None:
        self.assertTrue(validate_mac("AA:BB:CC:DD:EE:FF"))
        self.assertTrue(validate_mac("00-11-22-33-44-55"))
        self.assertFalse(validate_mac("not-a-mac"))
        self.assertTrue(validate_iface("wlan0"))
        self.assertFalse(validate_iface("eth0; rm -rf /"))

    def test_config_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp) / "cfg"
            custom_tools = Path(tmp) / "my_tools"
            custom_tools.mkdir()

            cfg = ToolkitConfig(config_dir=cfg_dir)
            cfg.base_path = custom_tools
            cfg.confirm_before_run = False
            cfg.save()

            reloaded = ToolkitConfig(config_dir=cfg_dir)
            self.assertEqual(reloaded.base_path, custom_tools)
            self.assertFalse(reloaded.confirm_before_run)

    def test_banners_non_empty(self) -> None:
        self.assertGreater(len(banner.BANNERS), 10)


if __name__ == "__main__":
    unittest.main()
