"""Contracts for the imperial cabinet, diplomatic missions and joint programmes."""
from pathlib import Path
import unittest

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]
FOCUS = ROOT / "common/national_focus"
PREFIX = "NW_DE_p_kaiser_"


def load(path):
    return parse((ROOT / path).read_text(encoding="utf-8-sig"))


class Reichspakt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = val(load(FOCUS / "nw_ger.txt"), "focus_tree")
        cls.f = {val(f, "id")[len(PREFIX):]: f for f in vals(tree, "focus")
                 if val(f, "id").startswith(PREFIX)}
        cls.joint = vals(load(FOCUS / "nw_reichspakt_joint.txt"), "joint_focus")
        cls.ev = {val(e, "id"): e for e in vals(load("events/nw_hohenzollern.txt"), "country_event")}

    def test_prussian_programme(self):
        for focus, file, name, bonuses in [
            ("home", "ger_mandates", "nwb_legacy_kaiser", {
                "neutrality_drift": .05, "drift_defence_factor": .10, "experience_gain_army": .20}),
            ("reform", "hohenzollern", "nwh_court", {
                "production_speed_buildings_factor": .10, "industrial_capacity_factory": .15,
                "production_factory_efficiency_gain_factor": .15, "consumer_goods_factor": -.20}),
        ]:
            ideas = val(val(load(f"common/ideas/nw_{file}.txt"), "ideas"), "country")
            self.assertEqual(val(val(self.f[focus], "completion_reward"), "add_ideas"), name)
            mod = val(val(ideas, name), "modifier")
            self.assertEqual({n.key: float(n.value) for n in mod}, bonuses)
        self.assertEqual(val(self.f["reform"], "cost"), "10")
        self.assertEqual(val(val(self.f["home"], "prerequisite"), "focus"), PREFIX + "charter")

    def test_missions_and_refusal(self):
        for parent, invitations in [("second", {"straits": "NOR", "swiss": "SWI", "ore": "SWE"}),
                                    ("passage", {"denmark": "DEN"})]:
            for key, tag in invitations.items():
                self.assertIn(PREFIX + parent, [val(q, "focus") for q in vals(self.f[key], "prerequisite")])
                reward = val(self.f[key], "completion_reward")
                self.assertEqual(val(val(reward, tag), "nwh_court_mission"), "yes")
                self.assertNotIn("add_to_faction", {n.key for n in walk(reward)})
        invite = vals(self.ev["nwhof.11"], "option")
        weights = []
        for option in invite:
            chance = val(option, "ai_chance")
            swiss, = [m for m in vals(chance, "modifier") if val(m, "tag") == "SWI"]
            weights.append(float(val(chance, "factor")) * float(val(swiss, "factor")))
        self.assertAlmostEqual(weights[0] / sum(weights), .1)
        options = vals(self.ev["nwhof.31"], "option")
        self.assertEqual(len(options), 2)
        self.assertIsNone(val(options[0], "create_wargoal"))
        self.assertNotIn("declare_war_on", {n.key for n in walk(options[1])})
        goal = val(options[1], "create_wargoal")
        self.assertEqual((val(goal, "type"), val(goal, "target")), ("annex_everything", "FROM"))

    def test_courts_resolve_before_works(self):
        def parents(key):
            return [vals(g, "focus") for g in vals(self.f[key], "prerequisite")]
        self.assertEqual(parents("envoys"), [[PREFIX + "denmark"]])
        self.assertCountEqual(parents("staff"), [[PREFIX + k] for k in ("benelux", "belgium", "lux")])
        offers = val(val(self.f["envoys"], "completion_reward"), "hidden_effect")
        for key, tag in [("benelux", "HOL"), ("belgium", "BEL"), ("lux", "LUX")]:
            letter = val(val(val(offers, tag), "if"), "country_event")
            self.assertEqual(val(letter, "id"), "nwhof.32")
            reward = val(val(self.f[key], "completion_reward"), "hidden_effect")
            self.assertTrue(val(val(reward, "if"), tag))
            goal = val(val(val(reward, "else"), "if"), "create_wargoal")
            self.assertEqual(val(goal, "target"), tag)
            self.assertNotIn("declare_war_on", {n.key for n in walk(reward)})

    def test_warsaw_and_eastern_reinforcements(self):
        fx = load("common/scripted_effects/nw_hohenzollern.txt")
        tr = load("common/scripted_triggers/nw_hohenzollern.txt")
        self.assertEqual(val(val(tr, "nwh_warsaw_offer"), "is_subject_of"), "SOV")
        accept = vals(self.ev["nwhof.20"], "option")[0]
        self.assertEqual(val(val(accept, "SOV"), "end_puppet"), "POL")
        self.assertEqual(val(accept, "nwh_accept"), "yes")
        branches = val(val(self.f["poland"], "completion_reward"), "hidden_effect")
        self.assertEqual(val(val(val(branches, "if"), "POL"), "country_event")[0].value, "nwhof.20")
        self.assertEqual([n.key for n in val(branches, "else_if")], ["limit", "if"])
        self.assertEqual(val(val(val(val(branches, "else_if"), "if"), "create_wargoal"), "target"), "POL")
        self.assertNotIn("customs_east", self.f)
        self.assertEqual(val(self.f["border_guard"], "cost"), "10")
        self.assertEqual(sum(n.key == "nwh_eastern_aid" for n in walk(val(fx, "nwh_partition"))), 4)
        self.assertIn("nwh_eastern_aid", {n.key for n in walk(self.f["border_guard"])})

    def test_settlements_and_short_conditions(self):
        for key in ["customhouses", "colony", "protectorate", "coast", "basra", "south"]:
            self.assertEqual([n.key for n in val(self.f[key], "available")],
                             ["hidden_trigger", "custom_trigger_tooltip"])
        self.assertEqual(val(val(self.f["asia"], "completion_reward"), "add_ideas"), "nwh_pacific_station")
        fx = load("common/scripted_effects/nw_hohenzollern.txt")
        formation = val(fx, "nwh_form_chi")
        self.assertCountEqual([val(n.value, "target") for n in walk(formation) if n.key == "annex_country"],
                              ["PRC", "GXC", "SHX", "YUN", "XSM"])
        self.assertEqual(val(val(val(self.f["arabistan"], "completion_reward"), "413"), "add_core_of"), "GVA")
        self.assertEqual([val(o, "name") for o in vals(self.ev["nwhof.33"], "option")][:3],
                         ["nwhof.33.a", "nwhof.33.b", "nwhof.33.c"])

    def test_hohenzollern_tooltip_targets(self):
        keys = {line.strip().split(":")[0] for line in
                (ROOT / "localisation/russian/nw_hohenzollern_l_russian.yml").read_text("utf-8-sig").splitlines()}
        for f in self.f.values():
            for n in walk(f):
                if n.key in ("tooltip", "custom_effect_tooltip") and n.value.startswith("nwh_"):
                    self.assertIn(n.value, keys)
        selectors = vals(load("common/scripted_localisation/nw_hohenzollern.txt"), "defined_text")
        self.assertEqual(len(selectors), 4)
        for selector in selectors:
            options = vals(selector, "text")
            self.assertIsNone(val(options[-1], "trigger"))
            for entry in options:
                self.assertIn(val(entry, "localization_key"), keys)

    def test_front_bonuses_are_local(self):
        mods = load("common/dynamic_modifiers/nw_hohenzollern.txt")
        for focus, key, recipient, enemy in [
            ("border_guard", "nwh_russian_front", "GER", "SOV"),
            ("persia", "nwh_karun_corps", "GVA", "PER"),
            ("persia", "nwh_karun_front", "GVA", "PER"),
        ]:
            fx = val(self.f[focus], "completion_reward")
            application, = [n.value for n in walk(fx) if n.key == "add_dynamic_modifier"
                            and val(n.value, "modifier") == key]
            self.assertEqual(val(application, "scope"), recipient)
            off = val(val(mods, key), "remove_trigger")
            self.assertEqual(val(val(val(off, recipient), "NOT"), "has_war_with"), enemy)
        karun = val(mods, "nwh_karun_front")
        self.assertEqual(float(val(karun, "army_defence_factor")), .20)
        self.assertEqual(float(val(karun, "army_attack_factor")), .10)

    def test_every_paris_outcome_settles_colonies_once(self):
        fx = load("common/scripted_effects/nw_hohenzollern.txt")
        choices = vals(self.ev["nwhof.33"], "option")
        self.assertEqual([[n.value for n in walk(o) if n.key == "nwh_restore_france"]
                          for o in choices], [["yes"], ["yes"], ["yes"], []])
        self.assertEqual(vals(val(fx, "nwh_restore_france"), "nwh_overseas_settlement"), ["yes"])
        overseas = val(fx, "nwh_overseas_settlement")
        self.assertEqual(val(overseas, "set_country_flag"), "nwh_paris_treaty")
        self.assertEqual(val(overseas, "nwh_settle_levant"), "yes")
        for tag in ["GWA", "GSW", "GEA", "GAM", "SIE"]:
            tag_scope = val(val(overseas, "if"), tag)
            self.assertEqual(val(val(tag_scope, "if"), "nwh_merge_governorate"), "yes")
        tr = load("common/scripted_triggers/nw_hohenzollern.txt")
        direct = val(tr, "nwh_levant_land")
        self.assertEqual(val(direct, "is_owned_by"), "GER")
        self.assertEqual(val(direct, "is_controlled_by"), "GER")
        self.assertCountEqual(vals(val(direct, "OR"), "is_core_of"), ["SYR", "LEB"])
        self.assertNotIn("TUR", [n.value for n in walk(direct) if n.key == "is_core_of"])
        self.assertCountEqual(vals(val(val(tr, "nwh_african_source"), "OR"), "tag"),
                              ["GWA", "GSW", "GEA", "GAM", "SIE"])
        levant = val(fx, "nwh_settle_levant")
        self.assertEqual(val(levant, "clr_country_flag"), "nwh_levant_pending")
        for tag in ["SYR", "LEB"]:
            self.assertEqual(val(val(val(levant, "if"), tag), "nwh_join_levant"), "yes")
        merge = val(val(val(fx, "nwh_join_levant"), "if"), "nwh_merge_governorate")
        self.assertEqual(merge, "yes")
        for tag in ("MAF", "GVA"):
            create = val(val(fx, "nwh_cede_" + tag.lower()), "if")
            self.assertEqual(val(create, "transfer_state_to"), tag)
            self.assertEqual(val(val(val(create, "GER"), "set_autonomy"), "target"), tag)
        self.assertNotIn("IRQ", [node.key for node in walk(levant)])

    def test_levant_mission_and_baghdad(self):
        fx = load("common/scripted_effects/nw_hohenzollern.txt")
        mission = val(val(load("common/decisions/nw_hohenzollern.txt"), "nwh_diplomacy"), "nwh_sixty_days")
        self.assertEqual(val(mission, "days_mission_timeout"), "60")
        self.assertEqual(val(val(val(mission, "timeout_effect"), "hidden_effect"), "nwh_levant_deadline"), "yes")
        self.assertEqual(val(val(self.f["syria"], "bypass"), "has_country_flag"), "nwh_paris_treaty")
        self.assertNotIn("declare_war_on", {n.key for n in walk(self.f["syria"])})
        start = val(val(fx, "nwh_back_levant"), "if")
        self.assertEqual([v.key for v in start if isinstance(v.value, list)
                          and val(v.value, "nwh_prepare_levant")], ["SYR", "LEB"])
        deadline = val(val(fx, "nwh_levant_deadline"), "if")
        self.assertEqual(val(val(val(deadline, "limit"), "NOT"), "has_country_flag"), "nwh_paris_treaty")
        for tag in ("SYR", "LEB"):
            self.assertEqual(val(val(deadline, tag), "nwh_recognise_levant"), "yes")
        peace = val(val(val(fx, "nwh_recognise_levant"), "if"), "if")
        self.assertEqual(val(val(peace, "limit"), "has_capitulated"), "no")
        self.assertEqual(val(val(peace, "if"), "white_peace"), "FRA")
        self.assertEqual(val(peace, "add_ideas"), "nwh_customs")
        for focus, targets in [("iraq", ["IRQ", "JOR"]), ("nejd", ["SAU"]), ("aden", ["OMA", "YEM"])]:
            reward = val(self.f[focus], "completion_reward")
            self.assertEqual([v.key for v in reward if isinstance(v.value, list)
                              and val(v.value, "nwh_arab_campaign")], targets)
        capital = val(val(fx, "nwh_arab_capital"), "if")
        for key in ["owns_state", "controls_state"]:
            self.assertEqual(val(val(capital, "limit"), key), "291")
        self.assertEqual(val(val(capital, "set_capital"), "state"), "291")
        on = val(load("common/on_actions/nw_hohenzollern.txt"), "on_actions")
        clauses = val(val(on, "on_capitulation"), "effect")
        guard, = [n.value for n in walk(clauses) if n.key == "if" and val(n.value, "nwh_arab_surrender")]
        self.assertEqual(val(val(guard, "limit"), "has_country_flag"), "nwh_arab_campaign_target")

    def test_colonial_flags(self):
        for tag in ["NW_HOF_IRQ", "NW_HOF_CHI", "MAF", "GVA"]:
            for folder, w, h in [("", 82, 52), ("medium", 41, 26), ("small", 10, 7)]:
                data = (ROOT / "gfx/flags" / folder / f"{tag}.tga").read_bytes()
                self.assertEqual((data[2], data[12], data[14], data[16], data[17]), (2, w, h, 32, 8))
                self.assertEqual(len(data[18:]), w * h * 4)
                self.assertGreater(data[20], data[18 + (h - 1) * w * 4 + 2])

    def test_joint_coverage_and_no_duplicate_grants(self):
        for path in FOCUS.glob("*.txt"):
            for tree in vals(load(path), "focus_tree"):
                self.assertEqual(vals(tree, "shared_focus").count("NW_RPK_office"), 1, path)
        self.assertEqual(val(val(self.f["staff"], "completion_reward"), "nwrp_convene"), "yes")
        fx = val(load("common/scripted_effects/nw_reichspakt.txt"), "nwrp_register")
        ids = [val(f, "id") for f in self.joint]
        self.assertCountEqual([n.value for n in walk(fx) if n.key == "unlock_national_focus"], ids)
        self.assertTrue({"complete_national_focus", "add_to_variable", "add_building_construction",
                         "add_equipment_to_stockpile"}.isdisjoint(n.key for n in walk(fx)))
        spirit = val(load("common/dynamic_modifiers/nw_reichspakt.txt"), "nwrp_member")
        linked = {n.value for n in spirit if isinstance(n.value, str) and n.value.startswith("nwrp_")}
        self.assertEqual(linked, {n.value[0].key for n in walk(fx) if n.key == "set_variable"})
        for f in self.joint:
            self.assertEqual(val(f, "dynamic"), "yes")
            for key in ["available", "joint_trigger"]:
                self.assertIn("nwrp_participant", {n.key for n in walk(val(f, key))})
            for n in walk(val(f, "completion_reward")):
                if n.key == "set_variable":
                    self.assertIn(n.value[0].key, linked)
                    self.assertTrue(any(q.value == n.value[0].value and q.key == n.value[0].key
                                        for q in walk(fx)), val(f, "id"))


if __name__ == "__main__":
    unittest.main()
