"""Check both plugin entry points and the installed resources they advertise."""
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ENGINE = SKILLS / "openkatana-editing"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class PackageTests(unittest.TestCase):
    def test_entry_points_and_skills(self):
        generic = read(ROOT / "plugin.json")
        codex = read(ROOT / ".codex-plugin/plugin.json")
        for key in ("name", "version", "author", "description"):
            self.assertEqual(generic[key], codex[key])
        self.assertEqual(generic["extensions"]["com.openai"]["interface"], codex["interface"])
        self.assertEqual((ROOT / codex["skills"]).resolve(), SKILLS)
        names = {file.parent.name for file in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(names, {"bimja-reel-studio", "openkatana-editing", "bimja-video-studio", "sequence-to-mp4"})
        for name in names:
            content = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(content.startswith(f"---\nname: {name}\ndescription: "))

    def test_packaged_links_and_assets(self):
        for doc in SKILLS.rglob("*.md"):
            for href in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in href and not href.startswith("#"):
                    target = (doc.parent / href.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(SKILLS) and target.is_file(), (doc, href))
        reel = SKILLS / "bimja-reel-studio"
        self.assertTrue((reel / "agents/openai.yaml").is_file())
        self.assertTrue((reel / "assets/icon.svg").is_file())
        self.assertTrue(read(reel / "references/reference-inventory.json")["items"])

    def test_pinned_engine_and_operation_inventory(self):
        lock = read(ENGINE / "references/engine-lock.json")
        catalog = read(ENGINE / "references/catalog.json")
        spec = importlib.util.spec_from_file_location("bridge", ENGINE / "scripts/openkatana_bridge.py")
        bridge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bridge)
        self.assertRegex(lock["commit"], r"^[0-9a-f]{40}$")
        self.assertEqual(bridge.PIN, lock["commit"])
        self.assertEqual(lock["tool_count"], 75)
        self.assertEqual(len(catalog), lock["tool_count"])
        names = {op["name"] for op in catalog}
        self.assertEqual(len(names), len(catalog))
        self.assertTrue({"create_project", "import_media", "render_hdr"} <= names)
        for op in catalog:
            self.assertTrue(op["name"].isidentifier())
            self.assertTrue(op["description"].strip())
            self.assertTrue(op["signature"].startswith("("))
