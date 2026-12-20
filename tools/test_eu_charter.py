"""Bounded checks of the charter scripts, not a game simulation."""
from pathlib import Path
from unittest import TestCase

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return parse((ROOT / name).read_text(encoding="utf-8-sig"))


def definitions(*files):
    return {n.key: n.value for p in files for n in read(p)}


TRIGGERS = definitions("common/scripted_triggers/nw_eu_charter.txt",
                       "common/scripted_triggers/nw_european_unity.txt")
EFFECTS = definitions("common/scripted_effects/nw_eu_charter.txt")
EVENTS = {val(e, "id"): e for e in vals(read("events/nw_eu_charter.txt"), "country_event")}


def terms(nodes, key):
    return {n.value for n in walk(nodes) if n.key == key and isinstance(n.value, str)}


class CharterTests(TestCase):
    @classmethod
    def setUpClass(cls):
        tree = val(read("common/national_focus/nw_sov.txt"), "focus_tree")
        cls.focuses = {val(f, "id"): f for f in vals(tree, "focus")}

    def test_all_opening_focuses_schedule_dispatch(self):
        opening = terms(TRIGGERS["nw_eu_charter_open"], "has_completed_focus")
        scheduled = {k for k, f in self.focuses.items()
                     if "yes" in terms(val(f, "completion_reward", []), "nw_eu_schedule_charter")}
        self.assertEqual(opening, scheduled)
        for k in scheduled:
            reward = val(self.focuses[k], "completion_reward")
            self.assertFalse(terms(reward, "nw_rpr_send_note_confederation"))
            self.assertFalse(terms(reward, "nw_rpr_send_confederation_invitation"))
        self.assertNotIn("NW_RP_soc_european_unity", opening)
        self.assertNotIn("NW_RP_soc_atlantic_delegations", opening)

    def test_major_and_minor_paths_do_not_trigger_early(self):
        routes = TRIGGERS["nw_eu_charter_open"]
        lookup = {val(val(n.value, "limit"), "tag"): terms(n.value, "has_completed_focus")
                  for n in routes if n.key in ("if", "else_if")}
        for tag, route in (("GER", "ger_directive"), ("FRA", "fra_directive"), ("AUS", "aus_answer")):
            self.assertEqual(lookup[tag], {"NW_RP_soc_" + route})
        for tag in "FIN SWE CZE POL SER GRE BEL HOL LUX".split():
            key = "NW_RP_soc_" + tag.lower()
            self.assertEqual(lookup[tag], {key + "_pressure", key + ("_invite" if tag == "LUX" else "_consent")})
        areas = {n.key for n in walk(val(routes, "else")) if n.key.startswith("nw_eu_area_")}
        self.assertEqual(areas, {n.key for n in walk(TRIGGERS["nw_eu_charter_land"]) if n.key.startswith("nw_eu_area_")})
        bypass = val(self.focuses["NW_RP_soc_ger_war"], "bypass")
        self.assertIn("yes", terms(bypass, "nw_eu_berlin_pact"))
        self.assertIn("nw_eu_berlin_pact_offer", terms(bypass, "has_country_flag"))

    def test_dispatch_filters_and_late_independence(self):
        eligible = TRIGGERS["nw_eu_charter_partner"]
        self.assertEqual(val(eligible, "is_subject"), "no")
        self.assertEqual(val(val(eligible, "NOT"), "original_tag"), "SWI")
        self.assertEqual(val(eligible, "nw_eu_mainland_country"), "yes")
        block = val(val(EFFECTS["nw_eu_dispatch_charters"], "every_country"), "limit")
        self.assertTrue({"nw_eu_charter_declined", "nw_eu_charter_pending", "nw_eu_charter_signed"}
                        <= terms(val(block, "NOT"), "has_country_flag"))
        hooks = val(read("common/on_actions/nw_eu_charter.txt"), "on_actions")
        self.assertIn("nw_eu_charter_review", terms(val(hooks, "on_monthly_SOV"), "set_country_flag"))
        self.assertIn("yes", terms(val(hooks, "on_daily_SOV"), "nw_eu_dispatch_charters"))

    def test_every_answer_rechecks_authority_and_hides_consequences(self):
        accept, refuse, stale = vals(EVENTS["nweucharter.1"], "option")
        for answer in (accept, refuse):
            self.assertEqual(val(val(answer, "trigger"), "nw_eu_charter_live"), "yes")
            self.assertIn("yes", terms(val(answer, "hidden_effect"), "nw_eu_charter_live"))
        annex = val(val(val(val(accept, "hidden_effect"), "if"), "SOV"), "annex_country")
        self.assertEqual(val(annex, "target"), "ROOT")
        self.assertEqual(val(val(stale, "trigger"), "nw_eu_charter_live"), "no")
        self.assertEqual({n.key for n in refuse}, {"name", "ai_chance", "trigger", "hidden_effect"})
        self.assertIn("yes", terms(val(refuse, "hidden_effect"), "nw_eu_settle_refusal"))
        self.assertFalse(terms(stale, "nw_eu_settle_refusal"))
        loc = ROOT / "localisation/russian/nw_eu_charter_l_russian.yml"
        for line in loc.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith((" nweucharter.1.", " nw_eu_charter_")):
                self.assertNotRegex(line.lower(), "ультиматум|цель войны|объявит войну|нападени")


class RefusalTests(TestCase):
    """Run the actual branches in the refusal and review effects with one respondent."""
    def setUp(self):
        self.shared = set()
        self.allied = True
        self.flags = {"SOV": set(), "GER": set()}
        self.actions = []
        self.goal = False

    def matches(self, nodes, who):
        def match(node):
            key, v = node.key, node.value
            if key == "NOT":
                return not any(match(n) for n in v)
            if key == "SOV":
                return self.matches(v, key)
            if key == "has_country_flag":
                return v in self.flags[who]
            if key in ("original_tag", "tag"):
                return who == v
            if key in ("is_faction_leader", "nw_eu_charter_sponsor"):
                return (who == "SOV") == (v == "yes")
            if key == "is_subject":
                return v == "no"
            if key == "has_war_with":
                return False
            if key == "is_in_faction_with":
                self.assertEqual((who, v), ("GER", "SOV"))
                return self.allied
            if key == "has_war_together_with":
                return bool(self.shared)
            if key == "has_wargoal_against":
                self.assertEqual((who, v), ("SOV", "ROOT"))
                return self.goal
            self.fail(key)
        return all(match(n) for n in nodes)

    def run_effect(self, nodes, who="GER"):
        taken = False
        for n in nodes:
            key, v = n.key, n.value
            if key == "limit":
                continue
            if key in EFFECTS:
                self.run_effect(EFFECTS[key], who)
            elif key == "if":
                taken = self.matches(val(v, "limit"), who)
                if taken:
                    self.run_effect(v, who)
            elif key == "else":
                if not taken:
                    self.run_effect(v, who)
            elif key == "every_country":
                if self.matches(val(v, "limit"), "GER"):
                    self.run_effect(v, "GER")
            elif key == "SOV":
                self.run_effect(v, key)
            elif key == "set_country_flag":
                self.flags[who].add(v)
            elif key == "clr_country_flag":
                self.flags[who].discard(v)
            elif key == "remove_from_faction":
                self.assertEqual((who, v), ("SOV", "ROOT"))
                self.actions.append("expel")
                self.allied = False
            elif key == "create_wargoal":
                self.assertEqual((who, val(v, "target"), val(v, "type")), ("SOV", "ROOT", "annex_everything"))
                self.assertFalse(self.allied or self.shared)
                self.goal = True
                self.actions.append("goal")
            elif key == "country_event":
                event = EVENTS[val(v, "id")]
                if val(event, "hidden") == "yes":
                    self.assertTrue(self.matches(val(event, "trigger"), who))
                    self.run_effect(val(event, "immediate"), who)
            else:
                self.fail(key)

    def test_ally_is_expelled_first(self):
        self.run_effect(EFFECTS["nw_eu_settle_refusal"])
        self.assertEqual(self.actions, ["expel", "goal"])

    def test_foreign_alliance_untouched(self):
        self.allied = False
        self.run_effect(EFFECTS["nw_eu_settle_refusal"])
        self.assertEqual(self.actions, ["goal"])

    def test_wait_for_last_joint_war_and_process_only_once(self):
        self.shared = {"A", "B"}
        self.run_effect(EFFECTS["nw_eu_settle_refusal"])
        self.shared.remove("A")
        self.run_effect(EFFECTS["nw_eu_review_refusals"], "SOV")
        self.assertTrue(self.allied)
        self.assertFalse(self.actions)
        self.assertIn("nw_eu_charter_waiting", self.flags["SOV"])
        self.shared.clear()
        for _ in range(2):
            self.run_effect(EFFECTS["nw_eu_review_refusals"], "SOV")
        self.assertEqual(self.actions, ["expel", "goal"])
        self.assertFalse(self.flags["GER"] or self.flags["SOV"])

