from pathlib import Path
import unittest

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]


def script(path):
    return parse((ROOT / path).read_text(encoding="utf-8-sig"))


class Danube(unittest.TestCase):
    def test_constituents(self):
        tree = val(script("common/national_focus/nw_generic_development.txt"), "focus_tree")
        grants = vals(tree, "shared_focus")
        crowns = val(script("common/scripted_triggers/nw_danube.txt"), "nw_danube_crown")
        self.assertEqual({n.value for n in walk(crowns) if n.key == "tag"}, {"HUN", "GAL", "CRO"})
        for tag, source in [("HUN", "hun"), ("CRO", "crown_diets"), ("GAL", "crown_diets")]:
            land = script(f"common/national_focus/nw_{source}.txt")
            local = [f for f in vals(land, "shared_focus") if val(f, "id").startswith(f"NW_{tag}_")]
            self.assertEqual(len(local), {"HUN": 9, "CRO": 14, "GAL": 8}[tag])
            self.assertIn(val(local[0], "id"), grants)
            for f in local:
                self.assertEqual(val(val(f, "allow_branch"), "tag"), tag)
                self.assertEqual(val(val(f, "available"), "nw_danube_land"), "yes")
        hidden = {val(f, "id") for f in vals(tree, "focus")
                  if val(val(f, "allow_branch", []), "nw_danube_restricted") == "no"}
        self.assertEqual(hidden, {"NWG_" + k for k in ("political_change", "lore_diplomacy", "lore_autonomy")})

    def test_independence_notice(self):
        event, = (e for e in vals(script("events/nw_danube.txt"), "country_event")
                  if val(e, "id") == "nw_danube.1")
        self.assertEqual(val(val(event, "trigger"), "is_subject"), "no")
        immediate = val(event, "immediate")
        self.assertIn("nwdc_constituent", vals(immediate, "clr_country_flag"))
        self.assertEqual(val(immediate, "mark_focus_tree_layout_dirty"), "yes")
        self.assertTrue(any(n.key == "keep_completed" and n.value == "yes" for n in walk(immediate)))

    def test_literal_targets(self):
        tree = val(script("common/national_focus/nw_aus.txt"), "focus_tree")
        for focus in vals(tree, "focus"):
            for n in walk(val(focus, "completion_reward")):
                self.assertNotIn(n.key, {"NED", "TAG", "DELTA"})
                if isinstance(n.value, str):
                    self.assertNotEqual(n.value, "NED")
                    self.assertNotIn("$", n.value)
