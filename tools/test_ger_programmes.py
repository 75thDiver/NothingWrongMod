"""Constitutional programmes, investment clocks and site constraints."""
from collections import Counter
import re
from unittest import TestCase

from validate_ger_parliament import ballot, parse, read, val, vals, walk


class CrownProgrammes(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guards = parse(read("common/scripted_triggers/nw_ger_concessions.txt"))
        cls.fx = parse(read("common/scripted_effects/nw_ger_concessions.txt"))
        cls.dec = val(parse(read("common/decisions/nw_ger_concessions.txt")), "nwi_board")
        tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
        cls.fs = {val(f, "id"): f for f in vals(tree, "focus")}

    def test_permitted_courses_and_placement(self):
        for head, kind, courses in [(0, "crown", 3), (9, "crown", 3), (8, "crown", 2),
                                    (10, "crown", 2), (3, "house", 2), (4, "house", 2),
                                    (15, "union", 1), (5, "emergency", 1), (0, "staff", 1),
                                    (1, "soviet", 0), (2, "labour", 0)]:
            flags = Counter(nwb_intro_done=True, nwb_settled=True, nwb_head=head)
            flags["nwb_" + ("crown" if kind == "staff" else kind)] = True
            flags["nwd_staff"] = kind == "staff"
            with self.subTest(head=head, kind=kind):
                root = self.fs["NW_DE_imperial_budget"]
                self.assertEqual(bool(courses), ballot(val(root, "allow_branch"), flags))
                x = int(val(root, "x")) + sum(int(val(o, "x")) for o in vals(root, "offset")
                                            if ballot(val(o, "trigger"), flags))
                self.assertEqual({0: 96, 1: 72, 2: 120, 3: 96}[courses], x)
                for mask, name, test in [(1, "ord", "army"), (2, "free", "free")]:
                    guard = val(self.guards, f"nwi_{test}_cabinet")
                    entry = self.fs[f"NW_DE_{name}_course"]
                    self.assertEqual(bool(courses & mask), ballot(guard, flags))
                    self.assertEqual(ballot(guard, flags), ballot(val(entry, "allow_branch"), flags))
                    flags["nwb_belligerent"] = True
                    self.assertFalse(ballot(guard, flags))
                    flags["nwb_belligerent"] = False

    def test_lines_never_cross_other_forks(self):
        segments = {}
        for k, f in self.fs.items():
            if not k.startswith(("NW_DE_ord_", "NW_DE_free_")):
                continue
            x, y = int(val(f, "x")), int(val(f, "y"))
            for group in vals(f, "prerequisite"):
                p = val(group, "focus")
                self.assertEqual(y - 1, int(val(self.fs[p], "y")))
                left, right = sorted([x, int(val(self.fs[p], "x"))])
                for a, b, parent, child in segments.get(y, []):
                    if parent != p and child != k:
                        self.assertTrue(b < left or a > right, (parent, child, p, k))
                segments.setdefault(y, []).append((left, right, p, k))

    def test_only_machine_tools_and_fortifications(self):
        bonuses = [n.value for k, f in self.fs.items() if k.startswith("NW_DE_ord_")
                   for n in walk(f) if n.key == "add_tech_bonus"]
        self.assertEqual({val(b, "technology") or val(b, "category") for b in bonuses},
                         {"improved_machine_tools", "advanced_machine_tools",
                          "assembly_line_production", "cat_fortification"})

    def test_private_contracts_and_debentures(self):
        def assigned(nodes, name):
            return [float(val(n.value, name)) for n in walk(nodes)
                    if n.key == "set_variable" and val(n.value, name) is not None]
        start = val(self.fx, "nwi_open_board")
        issue = val(self.fx, "nwi_issue_bonds")
        pay = val(self.fx, "nwi_pay_dividend")
        self.assertEqual([90], assigned(start, "nwi_quarter"))
        self.assertEqual([1, 2, 3, 4], assigned(issue, "nwi_project"))
        self.assertEqual([.8], assigned(start, "nwi_goods"))
        self.assertEqual([.9], assigned(val(self.dec, "nwi_subscribe"), "nwi_goods"))
        self.assertEqual([.8], assigned(pay, "nwi_goods"))
        self.assertEqual("60", val(val(self.dec, "nwi_debenture"), "days_mission_timeout"))
        self.assertEqual("var:nwi_days", val(val(self.dec, "nwi_contract"), "days_mission_timeout"))
        self.assertEqual("5", val(val(val(self.fx, "nwi_complete_order"), "random"), "chance"))
        for k in ("industrial_complex", "arms_factory", "dockyard", "infrastructure"):
            guard = val(self.guards, "nwi_site_" + k)
            self.assertEqual("yes", val(val(guard, "free_building_slots"), "include_constructions"))
            for n in walk(val(self.fx, "nwi_build_" + k)):
                self.assertNotEqual(n.key, "add_extra_state_shared_building_slots")
        self.assertCountEqual(["nwi_debenture", "nwi_contract", "nwi_cooling_off"],
                              [n.value for n in walk(val(self.fx, "nwi_close_board")) if n.key == "remove_mission"])
        self.assertEqual([30, 78, 51, 45, 39], assigned(val(self.fx, "nwi_sign_order"), "nwi_days"))

    def test_success_only_depends_on_reforms(self):
        restore = val(self.fx, "nwi_restore_odds")
        self.assertEqual("yes", val(val(self.fx, "nwi_open_board"), "nwi_restore_odds"))
        self.assertEqual("nwi_chance", val(restore, "clear_variable"))
        base = int(val(val(restore, "set_variable"), "nwi_success"))
        self.assertEqual(40, base)
        bonuses = {"register": 5, "bills": 5, "insurance": 5, "audit": 20, "savers": 5}
        rules = vals(restore, "if")
        self.assertEqual(len(bonuses), len(rules))
        for suffix, amount in bonuses.items():
            key = "NW_DE_free_industry_" + suffix
            rule, = (r for r in rules if val(val(r, "limit"), "has_completed_focus") == key)
            effect = "nwi_clean_contracts" if suffix == "audit" else "nwi_underwrite"
            self.assertEqual("yes", val(rule, effect))
            reward = val(self.fs[key], "completion_reward")
            self.assertEqual("yes", val(val(reward, "hidden_effect"), effect))
            self.assertEqual(amount, int(val(val(val(self.fx, effect), "add_to_variable"), "nwi_success")))
        self.assertEqual(80, base + sum(bonuses.values()))
        self.assertEqual("10", val(self.fs["NW_DE_free_industry_audit"], "cost"))
        completed = val(self.fx, "nwi_complete_order")
        roll, = (n for n in walk(completed) if n.key == "nwi_roll")
        self.assertEqual(("<", "nwi_success"), (roll.op, roll.value))
        self.assertFalse(any(n.key in ("nwi_chance", "nwi_success") for n in walk(completed)))

    def test_failed_contract_stops_only_its_own_crew(self):
        order = val(self.fx, "nwi_complete_order")
        failure = val(order, "else")
        self.assertEqual("30", next(val(v, "nwi_rest^nwi_idx") for v in vals(failure, "set_variable")
                              if val(v, "nwi_rest^nwi_idx")))
        self.assertEqual("1", val(val(failure, "add_to_variable"), "nwi_failed"))
        self.assertFalse(any(n.key in ("activate_mission", "nwi_quarter", "nwi_success")
                             for n in walk(order)))
        daily = parse(read("common/on_actions/nw_ger_concessions.txt"))
        self.assertTrue(any(n.key == "nwi_step_crews" for n in walk(daily)))
        step = val(val(self.fx, "nwi_step_crews"), "for_loop_effect")
        self.assertEqual("nwi_job^num", val(step, "end"))
        self.assertEqual("1", val(val(val(step, "if"), "subtract_from_variable"), "nwi_rest^nwi_idx"))
        self.assertTrue(any(n.key == "nwi_complete_order" for n in walk(val(step, "else_if"))))
        assign = val(val(self.fx, "nwi_assign_crews"), "for_loop_effect")
        self.assertTrue(any(n.key == "nwi_sign_order" for n in walk(val(assign, "else"))))
        self.assertFalse(any(n.key == "nwi_sign_order" for n in walk(val(assign, "if"))))
        self.assertTrue(val(val(val(self.fx, "nwi_sign_order"), "if"), "random_list"))
        for old in ("nwi_contract", "nwi_cooling_off"):
            self.assertFalse(any(n.key == "activate_mission" and n.value == old for n in walk(self.fx)))
            self.assertTrue(any(n.value == "days_mission_timeout@" + old
                                for n in walk(val(self.fx, "nwi_start_crews"))))

    def test_crew_boundaries_and_partial_load(self):
        cap = val(self.fx, "nwi_capacity")
        share = float(val(val(cap, "multiply_variable"), "nwi_workers"))
        offset = int(val(vals(cap, "add_to_variable")[0], "nwi_crews"))
        size = int(val(vals(cap, "divide_variable")[0], "nwi_crews"))
        self.assertEqual((.8, 15), (share, size))
        self.assertNotIn("nwi_goods", [n.value for n in walk(cap)])
        self.assertIn("nwi_crews", vals(cap, "round_variable"))
        for civ in range(501):
            workers = round(civ * share)
            count = round((workers + offset) / size)
            loads = [min(15, workers - size * i) for i in range(count)]
            self.assertEqual((workers + 14) // 15, count)
            self.assertEqual(sum(loads), workers)
            self.assertTrue(all(0 < n <= size for n in loads))
            if civ == 50:
                self.assertEqual([15, 15, 10], loads)
        self.assertEqual("nwi_crews", val(val(val(self.fx, "nwi_assign_crews"), "for_loop_effect"), "end"))
        self.assertEqual("15", val(val(val(self.fx, "nwi_locate"), "multiply_variable"), "nwi_work^nwi_idx"))
        reset = vals(val(self.fx, "nwi_close_board"), "clear_array")
        self.assertCountEqual([val(n.value, "array") for n in walk(cap) if n.key == "resize_array"]
                              + ["nwi_shown"], reset)

    def test_fixed_sites_and_dynamic_list(self):
        lock = val(val(self.fx, "nwi_locate"), "random_owned_controlled_state")
        self.assertTrue(any(n.key == "is_in_array" and val(n.value, "array") == "ROOT.nwi_site"
                            for n in walk(val(lock, "limit"))))
        self.assertTrue(any(n.key == "nwi_site^nwi_idx" and n.value == "PREV" for n in walk(lock)))
        result = val(val(val(self.fx, "nwi_complete_order"), "if"), "var:nwi_target")
        self.assertCountEqual([val(n.value, "type") for n in walk(result) if n.key == "add_building_construction"],
                              ["industrial_complex", "arms_factory", "dockyard", "infrastructure"])
        gui = val(parse(read("common/scripted_guis/nw_ger_concessions.txt")), "scripted_gui")
        grid = val(val(val(gui, "nwi_ledger"), "dynamic_lists"), "nwi_grid")
        self.assertEqual("nwi_shown", val(grid, "array"))
        self.assertEqual("nwi_row", val(grid, "value"))
        self.assertIn("[?nwi_site^nwi_row.GetName]", read("localisation/russian/nw_ger_concessions_l_russian.yml"))

    def test_programme_tooltips(self):
        loc = read("localisation/russian/nw_ger_crown_l_russian.yml")
        loc += read("localisation/russian/nw_ger_concessions_l_russian.yml")
        labels = set(re.findall(r"^ (nwi_\w+):0 ", loc, re.M))
        for nodes in [self.dec] + [f for k, f in self.fs.items() if k.startswith(("NW_DE_ord_", "NW_DE_free_"))]:
            for n in walk(nodes):
                if n.key in ("tooltip", "custom_effect_tooltip"):
                    self.assertIn(n.value, labels)
