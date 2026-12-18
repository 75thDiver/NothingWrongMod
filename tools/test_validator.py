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
