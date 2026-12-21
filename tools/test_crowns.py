"""Contracts for the 1936 commission and independence routes."""
from pathlib import Path
import unittest

from pdx_source import parse, val, vals


ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return parse((ROOT / name).read_text(encoding="utf-8-sig"))


def tree(name):
    return val(load(f"common/national_focus/nw_{name}.txt"), "focus_tree")


def focus_ids(nodes):
    return {val(node, "id") for node in vals(nodes, "focus")}


class Crowns(unittest.TestCase):
    def test_habsburg_status_requires_both_the_crown_and_vienna(self):
        state = val(load("common/autonomous_states/nw_federal_part.txt"), "autonomy_state")
        status = val(state, "id")
        self.assertEqual(status, "autonomy_nw_federal_part")
        allowed = val(state, "allowed")
        self.assertCountEqual([n.key for n in allowed], ["OVERLORD", "OR"])
        self.assertEqual([(n.key, n.value) for n in val(allowed, "OVERLORD")], [("tag", "AUS")])
        scenario = load("history/general/zz_nw_1936_scenario.txt")
        grants = {
            (country.key, val(grant, "target"))
            for country in scenario if isinstance(country.value, list)
            for grant in vals(country.value, "set_autonomy")
            if val(grant, "autonomy_state") == status
        }
        self.assertEqual(grants, {("AUS", tag) for tag in ("HUN", "CRO", "GAL")})
        self.assertCountEqual(
            [(n.key, n.value) for n in val(allowed, "OR")],
            [("tag", target) for _, target in grants],
        )
        self.assertEqual(val(val(state, "can_take_level"), "always"), "no")

    def test_only_successors_share_the_new_russia_tree(self):
        switch = val(load("common/scripted_effects/nw_home_rule.txt"), "nw_crown_switch_tree")
        for path, branch in (("if", "pol"), ("else_if", "fin")):
            with self.subTest(branch):
                initial = tree(branch)
                successor = tree(branch + "_free")
                self.assertNotIn("NW_NR_cooperation", vals(initial, "shared_focus"))
                self.assertEqual(vals(successor, "shared_focus").count("NW_NR_cooperation"), 1)
                self.assertTrue(focus_ids(initial).isdisjoint(focus_ids(successor)))
                self.assertEqual(val(val(successor, "country"), "factor"), "0")
                loader = val(val(switch, path), "load_focus_tree")
                self.assertEqual(val(loader, "tree"), val(successor, "id"))
                common = set(vals(initial, "shared_focus")) & set(vals(successor, "shared_focus"))
                if branch == "pol":
                    self.assertEqual(common, {"NW_POL_mills", "NW_POL_roll", "NW_POL_hangar", "NW_RPK_office"})
                    self.assertEqual(val(loader, "keep_completed"), "yes")
                else:
                    self.assertEqual(val(loader, "keep_completed"), "no")

    def test_commission_members_and_termination(self):
        history = val(load("history/general/zzz_nw_national_mechanics.txt"), "MAN")
        self.assertEqual({(v[0].key, v[0].value) for v in vals(history, "set_variable")
                          if v[0].key.startswith("nw_cond_")},
                         {("nw_cond_admin_a", "SOV"), ("nw_cond_admin_b", "JAP")})
        self.assertEqual(val(history, "nw_condominium_register"), "yes")
        effects = load("common/scripted_effects/nw_manchurian_commission.txt")
        end = val(effects, "nw_man_end_statute")
        self.assertEqual(val(end, "nw_condominium_close"), "yes")
        flags = set(vals(end, "clr_country_flag"))
        for side in ("ru", "jp"):
            self.assertTrue({f"nw_man_wait_{side}", f"nw_man_ok_{side}"} <= flags)
            route = val(val(effects, "nw_man_start_" + side), "if")
            self.assertEqual(val(val(route, "limit"), "has_country_flag"), "nw_man_ok_" + side)
            self.assertEqual(val(route, "nw_man_end_statute"), "yes")

    def test_withdrawal_and_survival(self):
        effects = load("common/scripted_effects/nw_manchurian_commission.txt")
        withdrawal = val(effects, "nw_man_north_withdraws")
        jp = val(val(val(withdrawal, "if"), "if"), "JAP")
        autonomy = val(jp, "set_autonomy")
        self.assertEqual(val(autonomy, "target"), "MAN")
        self.assertEqual(val(autonomy, "autonomy_state"), "autonomy_integrated_puppet")
        self.assertEqual(val(val(withdrawal, "else_if"), "white_peace"), "SOV")
        rise = val(val(effects, "nw_man_rise"), "if")
        decisions = val(load("common/decisions/nw_manchuria.txt"), "nw_man_statute")
        timer = val(decisions, val(rise, "activate_mission"))
        self.assertEqual(val(timer, "days_mission_timeout"), "90")
        self.assertEqual(val(val(timer, "timeout_effect"), "nw_man_recognition"), "yes")
        self.assertEqual(val(val(timer, "cancel_effect"), "nw_man_lay_down_arms"), "yes")

    def test_unification_requires_the_region_not_just_beijing(self):
        check = val(load("common/scripted_triggers/nw_manchurian_routes.txt"), "nw_man_china_united")
        states = {n.key for n in check if n.key.isdigit()}
        self.assertEqual(len(states), len(check))
        self.assertIn("716", states)
        self.assertGreater(len(states), 40)
        for region in check:
            self.assertEqual(val(region.value, "is_owned_by"), "MAN")
            self.assertEqual(val(region.value, "is_fully_controlled_by"), "MAN")


if __name__ == "__main__":
    unittest.main(verbosity=2)
