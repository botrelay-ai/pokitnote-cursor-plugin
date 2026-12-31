import importlib.util
import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PluginConfigTest(unittest.TestCase):
    def test_mcp_points_at_the_remote_server(self):
        raw = json.loads((ROOT / "mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(list(raw["mcpServers"]), ["pokitnote"])
        server = raw["mcpServers"]["pokitnote"]
        self.assertEqual(server["type"], "http")
        self.assertNotIn("command", server)
        self.assertNotIn("args", server)
        self.assertEqual(server["url"], "https://pokitnote.com/mcp")
        self.assertEqual(server["auth"]["CLIENT_ID"], "grok-bot")
        self.assertEqual(server["auth"]["scopes"], ["notes"])
        self.assertNotIn("CLIENT_SECRET", server["auth"])
        text = json.dumps(raw)
        self.assertNotIn("python", text.lower())
        self.assertNotIn("pnt_", text)
        self.assertNotIn("pnoa_", text)
        self.assertNotIn("pnor_", text)
        self.assertNotIn("POKITNOTE_API_BASE", text)
        self.assertNotIn("${", text)

    def test_the_local_server_is_not_shipped(self):
        self.assertFalse((ROOT / "server").exists())

    def test_marketplace_and_manifest(self):
        market = json.loads((ROOT / ".cursor-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(market["plugins"][0]["name"], "pokit-note")
        self.assertEqual(market["metadata"]["version"], "0.6.1")
        plugin = json.loads((ROOT / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["mcpServers"], "./mcp.json")
        self.assertEqual(plugin["version"], "0.6.1")
        self.assertNotIn("variables", plugin)
        self.assertNotIn("POKITNOTE_API_BASE", json.dumps(plugin))
        self.assertNotIn("pnt_", json.dumps(plugin))
        self.assertEqual(plugin["logo"], "assets/logo.png")
        logo = (ROOT / plugin["logo"]).read_bytes()
        self.assertTrue(logo.startswith(b"\x89PNG\r\n\x1a\n"))
        width, height = struct.unpack(">II", logo[16:24])
        self.assertEqual((width, height), (256, 256))

    def test_coffee_and_tea_follows_beverages(self):
        text = (ROOT / "skills/pokit-note/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Beverages, Coffee & Tea, Dairy & Eggs", text)
        self.assertIn(
            "Coffee beans, ground coffee, K-cups, and tea go in Coffee & Tea, not Beverages.",
            text,
        )

    def test_pet_food_follows_frozen_foods(self):
        text = (ROOT / "skills/pokit-note/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Frozen Foods, Pet Food, and Other", text)
        self.assertIn(
            "Dog and cat food, treats, and litter go in Pet Food.",
            text,
        )

    def test_mcp_url_must_be_literal_production(self):
        spec = importlib.util.spec_from_file_location(
            "validate_plugin", ROOT / "scripts" / "validate_plugin.py"
        )
        if spec is None or spec.loader is None:
            self.fail("could not load scripts/validate_plugin.py")
        validate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validate)

        self.assertIsNone(validate.resolved_mcp_url_problem("https://pokitnote.com/mcp"))
        self.assertIsNotNone(validate.resolved_mcp_url_problem("https://pokitnote.com/mcp/"))
        self.assertIsNotNone(validate.resolved_mcp_url_problem("${POKITNOTE_API_BASE}"))
        for url in ("https://stage.pokitnote.com/mcp", "https://api.pokitnote.com/mcp"):
            self.assertIsNotNone(validate.resolved_mcp_url_problem(url), url)
        skill = (ROOT / "skills/pokit-note/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("https://pokitnote.com/mcp", skill)
        self.assertNotIn("https://pokitnote.com/mcp/", skill)
        self.assertIn("no trailing slash", skill)
        self.assertIn("no address setting", skill)
        self.assertNotIn("Leave Pokit Note address unset", skill)
        self.assertNotIn("POKITNOTE_API_BASE", skill)


if __name__ == "__main__":
    unittest.main()
