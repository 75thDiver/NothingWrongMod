"""Static contracts for the political campaigns and their foreign replies."""
from functools import lru_cache
from pathlib import Path
import re
import unittest

from pdx_source import parse, val, vals, walk


ROOT = Path(__file__).resolve().parents[1]


def text(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


@lru_cache(None)
def tree(tag):
    root = parse(text(f"common/national_focus/nw_{tag}.txt"))
    return {val(f, "id"): f for f in vals(val(root, "focus_tree"), "focus")}


def groups(focus):
    return [set(vals(g, "focus")) for g in vals(focus, "prerequisite")]


def leaves(seq, key):
    return {n.value for n in walk(seq) if n.key == key and isinstance(n.value, str)}


class Campaigns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = vals(parse(text("events/nw_course.txt")), "country_event")
        cls.events = {val(e, "id"): e for e in raw}
        assert len(raw) == len(cls.events)

    def test_event_routes_and_strings(self):
        loc = text("localisation/russian/nw_course_l_russian.yml")
        keys = set(re.findall(r'^\s*([\w.]+):\d*\s*"[^"\n]+"', loc, re.M))
        sources = [ROOT / "common" / folder for folder in
                   ("national_focus", "scripted_effects", "decisions")] + [ROOT / "events"]
        calls = set()
        for folder in sources:
            for path in folder.glob("*.txt"):
                if path.name != "nw_course.txt" or folder.name != "events":
                    body = re.sub(r"#.*", "", text(path))
                    calls.update(re.findall(r"\bid\s*=\s*(nwcourse\.\d+)", body))
        for key, event in self.events.items():
            with self.subTest(event=key):
                self.assertEqual(val(event, "is_triggered_only"), "yes")
                self.assertIn(val(event, "title"), keys)
                self.assertIn(val(event, "desc"), keys)
                options = vals(event, "option")
                self.assertTrue(options)
                for opt in options:
                    self.assertIn(val(opt, "name"), keys)
                for n in walk(event):
                    if n.key == "add_to_war":
                        self.assertEqual(len(vals(n.value, "hostility_reason")), 1)
        # Exclude event cycles that have no entry point outside the file.
        pending = list(calls)
        while pending:
            for child in leaves(self.events[pending.pop()], "id"):
                if child.startswith("nwcourse.") and child not in calls:
                    calls.add(child)
                    pending.append(child)
        self.assertEqual(calls, set(self.events))

    def test_kaiser_and_congress(self):
        ger = tree("ger")
        k = "NW_DE_p_kaiser_"
        for node, required in {
            "agreement": ("centre", "dnvp", "nlp"),
            "epoch": ("home", "staff", "reform"),
            "settlement": ("east", "west", "south", "asia"),
        }.items():
            self.assertEqual(groups(ger[k + node]), [{k + q} for q in required])
        for node, arms in {"passage": ("vienna", "danube"), "coast": ("rally", "protectorate")}.items():
            self.assertEqual(groups(ger[k + node]), [{k + q for q in arms}])
        s = "NW_DE_p_spd_"
        self.assertEqual(groups(ger[s + "congress"]), [{s + "a4"}, {s + "b4"}])
        self.assertNotIn("nwcompact.1", leaves(ger[s + "mandate"], "id"))
        self.assertIn("nwcompact.1", leaves(ger[s + "congress"], "id"))

    def test_postwar_promises(self):
        ger = tree("ger")
        victory = val(parse(text("common/scripted_effects/nw_ger_fronts.txt")), "nwb_end_front")
        routes = {}
        for node in walk(victory):
            if node.key not in ("if", "else_if"):
                continue
            flags = leaves(val(node.value, "limit", []), "has_country_flag")
            for flag in flags:
                if flag.startswith("nwx_pledge_"):
                    call = val(node.value, "country_event")
                    self.assertEqual(val(call, "days"), "7")
                    self.assertEqual(val(node.value, "clr_country_flag"), flag)
                    routes[flag] = val(call, "id")
        self.assertEqual(len(set(routes.values())), 22)
        for flag, event in routes.items():
            k = "NW_DE_war_" + flag.removeprefix("nwx_pledge_") + "_"
            self.assertIn(flag, leaves(ger[k + "end"], "set_country_flag"))
            self.assertIn(k + "civil4", leaves(ger[k + "end"], "has_completed_focus"))
            self.assertIn({k + "civil3", k + "civil4"}, groups(ger[k + "civil5"]))
            self.assertEqual(len(vals(self.events[event], "option")), 2)

    def test_red_congress(self):
        decisions = val(parse(text("common/decisions/nw_course.txt")), "nwx_congress")
        for i in range(3):
            d = val(decisions, f"nwx_congress_{i}")
            self.assertEqual(val(val(val(d, "target_root_trigger"), "check_variable"), "nwb_head"), "1")
            checks = val(val(d, "available"), "FROM")
            self.assertEqual(val(checks, "is_subject_of"), "ROOT")
            self.assertIn("nwx_recess", leaves(checks, "has_country_flag"))
            self.assertIn("nwx_kpd_contact", leaves(checks, "has_country_flag"))
            self.assertEqual(val(checks, "has_war"), "no")
            effect = val(d, "complete_effect")
            if i < 2:
                self.assertIn("90", leaves(effect, "days"))
                self.assertFalse(val(effect, "annex_country"))
            else:
                self.assertEqual(val(val(effect, "annex_country"), "target"), "FROM")

    def test_british_missions(self):
        eng = tree("eng")
        ends = [k for k in eng if k.startswith("NW_ENG_mission_") and k.endswith("_final")]
        self.assertEqual(len(ends), 9)
        for end in ends:
            req = groups(eng[end])
            self.assertIn({end.removesuffix("final") + "joint"}, req)
            self.assertTrue(any(g and all("charter" in k for k in g) for g in req))
        self.assertFalse(any(n.key == "add_to_war" for n in walk(self.events["nwcourse.27"])))
        self.assertIn("GER", leaves(self.events["nwcourse.30"], "enemy"))

    def test_dominion_quorum(self):
        live = val(parse(text("common/scripted_triggers/nw_course.txt")), "nwx_live_charter")
        pairs = vals(val(live, "OR"), "AND")
        expected = {("AST", "CAN"), ("CAN", "NZL"), ("AST", "NZL")}
        self.assertEqual({tuple(sorted(n.key for n in pair)) for pair in pairs}, expected)
        for pair in pairs:
            for country in pair:
                self.assertEqual(val(country.value, "has_country_flag"), "nwx_seal")
                self.assertEqual(val(country.value, "has_capitulated"), "no")
                self.assertEqual(val(val(country.value, "NOT"), "has_war_with"), "ROOT")
        end = tree("eng")["NW_ENG_mission_union_final"]
        for field in ("available", "completion_reward"):
            self.assertEqual(leaves(val(end, field), "nwx_live_charter"), {"yes"})
        fallback = val(val(parse(text("common/decisions/nw_fleet.txt")), "nwf_federal"), "nwf_local_bill")
        self.assertEqual(val(val(fallback, "visible"), "nwx_live_charter"), "no")

    def test_capitulation_credit(self):
        actions = parse(text("common/on_actions/nw_fleet.txt"))
        checks = 0
        for n in walk(actions):
            if n.key == "if" and any(f.startswith("nwx_beat_") for f in leaves(n.value, "set_country_flag")):
                limit = val(n.value, "limit")
                self.assertIn(val(val(limit, "FROM"), "tag"), ("GER", "ENG"))
                self.assertTrue(val(val(limit, "FROM"), "has_country_flag"))
                self.assertEqual(val(limit, "has_war_with"), "FROM")
                checks += 1
        self.assertEqual(checks, 5)

    def test_diplomatic_territorial_limits(self):
        for event, state in ((65, "86"), (68, "215")):
            reply = self.events[f"nwcourse.{event}"]
            self.assertEqual(leaves(reply, "owns_state"), {state})
            self.assertEqual(leaves(reply, "controls_state"), {state})
            goals = [n.value for n in walk(reply) if n.key == "create_wargoal"]
            self.assertTrue(goals)
            for goal in goals:
                self.assertEqual(val(goal, "type"), "take_state_focus")
                self.assertEqual([n.value for n in val(goal, "generator")], [state])


if __name__ == "__main__":
    unittest.main()
