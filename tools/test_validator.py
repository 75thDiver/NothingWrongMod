"""Positive and deliberately corrupted samples. Does not write into game directories."""

import tempfile
from pathlib import Path
import unittest

from hoi4_checks import Scan, blocked, prerequisites
from pdx_source import ParseError, parse, val, vals


class GrammarTests(unittest.TestCase):
    def test_comments_strings_ranges_and_repeated_keys(self):
        src = '\ufefft = { # }\n x = "# { \\"word\\" }" x = -2.5 a >= 2 b <= 1 c != 3 }'
        nodes = val(parse(src), "t")
        self.assertEqual(len(vals(nodes, "x")), 2)
        self.assertEqual([n.op for n in nodes], ["=", "=", ">=", "<=", "!="])
        self.assertEqual(src[nodes[1].begin : nodes[1].end], "x = -2.5")

    def test_unclosed_and_missing_values(self):
        for error in (
            "a = {",
            "a = }",
            "a = = 1",
            "a = > 3",
            "}",
            'a = "bad',
            "a = { x = }",
            "x =",
        ):
            with self.subTest(error=error), self.assertRaises(ParseError) as fail:
                parse("# ignore {\n" + error)
            self.assertEqual(fail.exception.line, 2)

    def test_lists_arrays_and_parameters(self):
        tree = parse("a = { 1 1 2 } x = var:foo^index $TAG$ = { country_event = a.1 }")
        self.assertEqual([n.value for n in val(tree, "a")], ["1", "1", "2"])
        self.assertEqual(val(tree, "x"), "var:foo^index")
        self.assertEqual(val(val(tree, "$TAG$"), "country_event"), "a.1")

    def test_graph(self):
        req = prerequisites(
            parse("prerequisite = { focus = B focus = C } prerequisite = { focus = D }")
        )
        self.assertEqual(req, [("B", "C"), ("D",)])
        plan = {"A": req, "B": [("A",)], "C": [], "D": []}
        self.assertFalse(blocked(plan))
        plan["D"] = [("A",)]
        self.assertEqual(blocked(plan), {"A", "B", "D"})


class ScriptTests(unittest.TestCase):
    def inspect_file(self, rel, source, loc=()):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(source, encoding="utf-8-sig")
            scan = Scan(root)
            scan.file(p)
            scan.finish(loc)
            return "\n".join(scan.errors)

    def test_synchronized_tokens_are_bare_names_only(self):
        path = "common/synchronized_dynamic_tokens/nw_rail.txt"
        self.assertFalse(self.inspect_file(path, "train_equipment\ncoal"))
        self.assertIn("synchronized token", self.inspect_file(path, "coal = yes"))
        self.assertIn("top-level", self.inspect_file("common/ideas/nw_sample.txt", "coal"))

    def test_event_power_and_experience_spellings(self):
        source = (
            "add_namespace = nw_a country_event = { id = nw_a.1 "
            "trigger = { political_power > 49 } "
            "immediate = { add_army_experience = 10 } }"
        )
        path = "events/nw_a.txt"
        result = self.inspect_file(path, source)
        self.assertIn("has_political_power", result)
        self.assertIn("use army_experience", result)
        corrected = source.replace("political_power", "has_political_power").replace(
            "add_army_experience", "army_experience"
        )
        self.assertFalse(self.inspect_file(path, corrected))

    def test_valid_colour_and_state_trigger(self):
        self.assertFalse(
            self.inspect_file("common/countries/nw_a.txt", "color = rgb { 1 2 3 }")
        )
        self.assertFalse(
            self.inspect_file(
                "events/nw_a.txt",
                "add_namespace = nw_a country_event = { id = nw_a.1 trigger = { NOT = { OR = { tag = GER tag = FRA } } } }",
            )
        )

    def test_missing_namespace_duplicate_and_missing_event(self):
        src = "country_event = { id = nw_example.1 option = { country_event = { id = nw_example.3 } } }"
        result = self.inspect_file("events/nw_test.txt", src + src)
        for part in (
            "missing namespace",
            "duplicate event",
            "unknown event nw_example.3",
        ):
            self.assertIn(part, result)

    def test_joint_is_not_regular_focus(self):
        src = "joint_focus = { id = NW_a prerequisite = { focus = NW_absent } }"
        result = self.inspect_file(
            "common/national_focus/nw_new_russia_joint.txt", src, ["NW_a"]
        )
        for part in (
            "member gate",
            "unknown focus NW_absent",
            "missing Russian key NW_a_desc",
        ):
            self.assertIn(part, result)

    def test_stale_references(self):
        src = 'nw_sample = { add_ideas = nw_bad recruit_character = nw_absent load_oob = "NW_bad" nw_missing = yes activate_mission = nw_none }'
        result = self.inspect_file("common/scripted_effects/nw_test.txt", src)
        for kind in ("asset", "call", "idea", "character", "decision"):
            self.assertIn("unknown " + kind, result)

    def test_versioned_names_are_diagnostics_but_dates_are_not(self):
        for path, data in (
            ("events/91_nw_example.txt", "add_namespace = nw_test"),
            ("events/nw_test.txt", "add_namespace = nw91_test"),
            (
                "interface/nw_test.gfx",
                'spriteType = { name = "GFX_goal_nw91_example" }',
            ),
        ):
            with self.subTest(path=path):
                self.assertIn("versioned NW", self.inspect_file(path, data))
        self.assertFalse(
            self.inspect_file("history/units/NW_SOV_1936.txt", "units = {}")
        )

    def test_scenario_visibility_and_offset(self):
        from hoi4_checks import scenario_views

        tree = parse("""
        focus = { id = first allow_branch = { NOT = { has_completed_focus = NW_RP_eagle } } }
        focus = { id = second prerequisite = { focus = first } }
        focus = {
          id = third allow_branch = { has_completed_focus = NW_RP_eagle }
          offset = { x = 2 y = -1 trigger = { has_completed_focus = NW_RP_eagle } }
        }
        focus = { id = fourth relative_position_id = third prerequisite = { focus = third } }
        """)
        positions = {
            "first": (0, 0),
            "second": (1, 1),
            "third": (3, 3),
            "fourth": (4, 4),
        }
        cases = dict(scenario_views("NW_SOV_tree", tree, {}, positions))
        self.assertEqual(set(cases["imperial"]), {"first", "second"})
        self.assertEqual(cases["republic"], {"third": (5, 2), "fourth": (6, 3)})

    def test_engine_diagnostics(self):
        for rel, text, kind in (
            (
                "common/scripted_effects/a.txt",
                "a = { add_advisor_role = { advisor = { allowed = { tag = SOV } } } }",
                "runtime advisor",
            ),
            (
                "common/scripted_triggers/a.txt",
                "a = { NOR = { is_core_of = CHI } }",
                "Norway",
            ),
            (
                "common/decisions/a.txt",
                "a = { b = { allowed = { has_character = abc } } }",
                "has_character",
            ),
            (
                "history/countries/A.txt",
                'if = { limit = { always = no } } else = { set_air_oob = "BAD" }',
                "standalone else",
            ),
        ):
            with self.subTest(rel=rel):
                self.assertIn(kind, self.inspect_file(rel, text))


if __name__ == "__main__":
    unittest.main()
