"""Small regression fixtures plus integrity checks of the checked-in snapshot."""

import csv
import importlib.util
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from atlas import tags, kind, scan
from focus_delta import definitions, signature
from event_links import inspect
from sources import excerpt

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import pdx_source


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


class Lab(unittest.TestCase):
    def test_links(self):
        for p in HERE.glob("*.md"):
            for url in re.findall(r"\]\(([^)]+)\)", p.read_text()):
                if not url.startswith(("https://", "http://", "#")):
                    self.assertTrue((p.parent / url.split("#")[0]).exists(), (p, url))

    def test_code_blocks(self):
        found = 0
        for p in HERE.glob("*.md"):
            for block in re.findall(r"```pdx\n(.*?)\n```", p.read_text(), re.S):
                self.assertTrue(pdx_source.parse(block))
                found += 1
        self.assertGreaterEqual(found, 12)

    def test_event(self):
        sample = """country_event = {
            id = page.1 # country_event = no.1
            hidden = yes
            immediate = { country_event = { id = page.2 days = 1 } }
            option = {
                name = "brace } or country_event = no.2"
                country_event = page.3
                effect_tooltip = { country_event = page.4 }
            }
        }"""
        self.assertEqual(
            list(inspect(sample)),
            [("page.1", True, [("page.2", True), ("page.3", False)])],
        )
        self.assertEqual([x[0] for x in tags(sample, "events")], ["page.1"])

    def test_focus(self):
        sample = """focus_tree = { id = demo
          focus = { id = branch prerequisite = { focus = A focus = B }
             prerequisite = { focus = C } x = -2 y = 1 }
          shared_focus = other
        }"""
        [(name, (_, links, position))] = definitions(sample)
        self.assertEqual(name, "branch")
        self.assertEqual(
            links, (("prerequisite", ("A", "B")), ("prerequisite", ("C",)))
        )
        self.assertEqual(position, ("", "-2", "1"))
        self.assertEqual(
            [x[0] for x in tags(sample, "common/national_focus")], ["branch", "demo"]
        )
        self.assertEqual(signature(sample), signature(sample + " # comment"))
        self.assertNotEqual(signature(sample), signature(sample.replace("C", "D")))

    def test_scan(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            p = root / "common/decisions/categories/sample.txt"
            p.parent.mkdir(parents=True)
            p.write_text("campaign={ allowed={ always=yes } }")
            self.assertEqual(
                [x[0] for x in tags(p.read_text(), kind(p.relative_to(root)))],
                ["campaign"],
            )
            (p.parent.parent / "example.txt").write_text(
                "campaign={ conference={timeout_effect={country_event = a.2}} }"
            )
            _, dirs, _ = scan(("test", root, {}))
            self.assertEqual(dirs["common/decisions"]["timeout"], 1)
            self.assertEqual(dirs["common/decisions"]["calls"], 1)
            self.assertEqual(dirs["common/decisions/categories"]["decisions"], 0)
            with self.assertRaises(ValueError):
                excerpt(p, 1, 2)

    def test_gfx(self):
        path = PROJECT / ".agents/skills/hoi4-gfx-searcher/scripts/search_gfx.py"
        spec = importlib.util.spec_from_file_location("search_gfx", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls = next(v for v in vars(mod).values() if hasattr(v, "parse_gfx_file"))
        with TemporaryDirectory() as d:
            p = Path(d) / "goals.gfx"
            p.write_text(
                'spriteType = { name = "GFX_lab_one" texturefile = "one.dds" }\nSpriteType = { name = GFX_lab_two textureFile = "two.dds" }'
            )
            db = cls(Path(d))
            self.assertEqual(db.parse_gfx_file(p), 2)
            for name in ("GFX_lab_one", "GFX_lab_two"):
                self.assertEqual(db.search_by_id(name, exact=True)[0].name, name)

    def test_indexes(self):
        sums = {}
        for filename, key in [
            ("folders.csv", "focus"),
            ("folders.csv", "event"),
            ("focus_delta.csv", "total"),
            ("event_links.csv", "events"),
        ]:
            sums[key] = sum(int(row[key]) for row in rows(filename))
        self.assertEqual(sums["focus"], sums["total"])
        self.assertEqual(sums["event"], sums["events"])
        for row in rows("focus_delta.csv"):
            if row["project"] != "V":
                self.assertEqual(
                    int(row["total"]),
                    sum(int(row[k]) for k in ("same", "new_id", "changed")),
                )
        for row in rows("sources.csv"):
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")
            self.assertLessEqual(int(row["start"]), int(row["end"]))

    def test_presentation_bindings(self):
        catalog = list(rows("super_catalog.csv"))
        for project, flag, sprite in [
            ("KX", "GER_Second_Weltkrieg", "GFX_SPEVNT_Second_Weltkrieg"),
            (
                "TFR",
                "FAF_third_european_war_super_event_monarchist_flag",
                "GFX_ThirdEuropeanWar_Monarchists",
            ),
        ]:
            matches = [
                r for r in catalog if r["project"] == project and r["read_flags"] == flag
            ]
            self.assertEqual(len(matches), 1)
            row = matches[0]
            self.assertIn(sprite, row["sprites"].split())
            self.assertIn("get_super_event_title", row["text_functions"].split())
            self.assertTrue(row["textures"])
            self.assertFalse(row["not_cleared_here"])
        self.assertFalse([r for r in catalog if r["unresolved_paths"]])

    def test_wiki(self):
        links = re.findall(
            r"\| \[[^]]+\]\(https://hoi4.paradoxwikis.com/([^)]*)\)",
            (HERE / "WIKI.md").read_text(),
        )
        self.assertEqual(len(links), 54)
        self.assertEqual(len(set(links)), 54)


if __name__ == "__main__":
    unittest.main()
