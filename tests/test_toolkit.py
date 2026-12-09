"""Unit tests for Bollua_CLItool core modules and runners."""

import tempfile
import unittest
from pathlib import Path

import banner
from core.catalog import TOOL_CATALOG, tools_by_category
from core.config import ToolkitConfig
from runners.tools import build_sqlmap_command, validate_iface, validate_mac


class TestBolluaCLITool(unittest.TestCase):
    def test_catalog_categories_populated(self) -> None:
        self.assertGreaterEqual(len(tools_by_category("pentest")), 4)
        self.assertGreaterEqual(len(tools_by_category("calculation")), 3)
        self.assertGreaterEqual(len(tools_by_category("utility")), 2)
        self.assertIn("sqlmap", TOOL_CATALOG)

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
        # Ensure old broken short flags are gone
        self.assertNotIn("-d", custom)
        self.assertNotIn("-l", custom)
        self.assertNotIn("-risk", custom)

    def test_mac_and_iface_validators(self) -> None:
        self.assertTrue(validate_mac("AA:BB:CC:DD:EE:FF"))
        self.assertTrue(validate_mac("00-11-22-33-44-55"))
        self.assertFalse(validate_mac("not-a-mac"))
        self.assertFalse(validate_mac("AA:BB:CC:DD:EE:GG"))

        self.assertTrue(validate_iface("wlan0"))
        self.assertTrue(validate_iface("enp0s31f6"))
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
        for art in banner.BANNERS:
            self.assertTrue(art.strip())


if __name__ == "__main__":
    unittest.main()
