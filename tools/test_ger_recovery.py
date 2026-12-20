"""Static regression tests for German civil-war orders and postwar settlement."""
from itertools import permutations, product
from unittest import TestCase

from validate_ger_parliament import german_views, parse, read, val, vals, walk


def entries(path):
    return parse(read(f"common/{path}/nw_ger_recovery.txt"))


def flags(nodes, key):
    return {n.value for n in walk(nodes) if n.key == key and isinstance(n.value, str)}


class GermanRecovery(TestCase):
    @classmethod
    def setUpClass(cls):
        tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
        cls.foci = {val(f, "id"): f for f in vals(tree, "focus")}
        cls.routes = german_views(tree)
        cls.peace = german_views(tree, postwar=True)
        cls.triggers = {n.key: n.value for n in entries("scripted_triggers")}
        cls.commands = val(entries("decisions"), "nwa_orders")
        cls.sides = {k[6:] for k in cls.routes if k.startswith("front_")}

    def match(self, nodes, attacker, enemy, side=None, combine=all):
        """Evaluate the actual target predicates for two different countries at war."""
        side = side or attacker
        def test(n):
            key, v = n.key, n.value
            if key in ("AND", "OR", "NOT", "FROM"):
                matched = self.match(v, attacker, enemy, enemy if key == "FROM" else side,
                                     any if key in ("OR", "NOT") else all)
                return not matched if key == "NOT" else matched
            if key in self.triggers:
                return self.match(self.triggers[key], attacker, enemy, side) == (v == "yes")
            if key == "tag":
                return side == v
            if key == "has_country_flag":
                active = {"nwb_front_" + side, "nwb_belligerent", "nwa_orders_open"}
                if side in {"bvp", "rhein", "city", "polish", "saxony", "wur"}:
                    active.add("nwb_regional")
                return v in active
            if key in ("exists", "has_capitulated", "has_global_flag", "has_war_with"):
                return v == {"exists": "yes", "has_capitulated": "no", "has_global_flag": "nw_september_war",
                             "has_war_with": "FROM"}[key]
            self.fail(f"Unknown order condition {key}")
        return combine(test(n) for n in nodes)

    def test_orders_for_all_pairs(self):
        self.assertEqual(len(self.sides), 22)
        def orders(a, b):
            return [n.key for n in self.commands if self.match(val(n.value, "target_trigger"), a, b)]
        for a, b in permutations(self.sides, 2):
            self.assertEqual(len(orders(a, b)), 1, (a, b))
        for a, b in product(self.sides, ("FRA", "AUS")):
            self.assertFalse(orders(a, b), (a, b))
        self.assertEqual(orders("kpd", "court"), ["nwa_rival"])
        self.assertEqual(orders("court", "bvp"), ["nwa_rival"])

    def test_orders_share_the_front_reserve(self):
        for side in self.sides:
            root = self.foci[f"NW_DE_war_{side}_open"]
            self.assertIn("nwa_orders_open", flags(val(root, "completion_reward"), "set_country_flag"))
        for order in self.commands:
            action = order.value
            self.assertEqual(val(val(action, "targeted_modifier"), "tag"), "FROM")
            self.assertEqual(val(action, "days_remove"), "30")
            self.assertIn("nwb_busyfront", flags(val(action, "available"), "has_country_flag"))
            timer = val(val(action, "complete_effect"), "set_country_flag")
            self.assertEqual((val(timer, "flag"), val(timer, "days")), ("nwb_busyfront", "30"))
            self.assertEqual(val(val(val(action, "cancel_trigger"), "NOT"), "nwa_opponent"), "yes")

    def test_no_german_bonus_against_france(self):
        fronts = val(parse(read("common/decisions/nw_fleet.txt")), "nwf_fronts")
        for stance in ("push", "cover"):
            opt = val(fronts, f"nwf_{stance}_fra_start")
            self.assertEqual(flags(opt, "has_completed_focus"), {"NW_ENG_mission_strike_sail"})
        for file in ("nw_ger", "nw_ger_bund", "nw_ger_bund_joint", "nw_ger_land"):
            self.assertNotIn("nwf_push_fra", read(f"common/national_focus/{file}.txt"))
            self.assertNotIn("nwf_cover_fra", read(f"common/national_focus/{file}.txt"))

    def test_settlement_forks_for_every_cabinet(self):
        after = {k for k in self.foci if k.startswith("NW_DE_restore_")}
        self.assertEqual(len(after), 14)
        for route, baseline in self.routes.items():
            self.assertTrue(after.isdisjoint(baseline))
            added = set(self.peace[route]) - set(baseline)
            if route.startswith("front_") or route in ("start", "budget"):
                self.assertFalse(added)
                continue
            self.assertEqual(added, after)
            for a, b in product(("civil", "arm"), ("leave", "school")):
                pending = after - {f"NW_DE_restore_{k}" for k in (a, b, "rhine")}
                done = set()
                while pending:
                    take = {k for k in pending if all(done.intersection(vals(g, "focus"))
                            for g in vals(self.foci[k], "prerequisite"))}
                    self.assertTrue(take, (route, pending))
                    pending -= take
                    done |= take
                self.assertIn("NW_DE_restore_peace", done)

    def test_alsace_is_not_a_domestic_province_after_loss(self):
        guarded = [f for f in self.foci.values() if val(val(f, "available", []), "nwa_held") == "yes"]
        self.assertGreaterEqual(len(guarded), 5)
        for f in guarded:
            if not val(f, "mutually_exclusive"):
                self.assertEqual(val(val(val(f, "bypass"), "NOT"), "nwa_held"), "yes")
        held = self.triggers["nwa_held"]
        self.assertEqual((val(held, "owns_state"), val(held, "controls_state")), ("28", "28"))
        self.assertEqual(val(val(self.triggers["nwa_claimant"], "FRA"), "owns_state"), "28")
        self.assertEqual(val(val(self.foci["NW_DE_restore_rhine"], "bypass"), "owns_state"), "28")
        self.assertIn("nwa_held = yes", read("common/scripted_effects/nw_ger_session.txt"))
        self.assertIn("nwa_held = yes", read("common/scripted_effects/nw_ger_parliament.txt"))

    def test_winner_and_local_revolt_are_separate(self):
        hooks = read("common/on_actions/nw_ger_september.txt")
        self.assertLess(hooks.index("nwa_record_loss = yes"), hooks.index("annex_country ="))
        self.assertLess(hooks.index("nwa_victory = yes"), hooks.index("nwb_end_front = yes"))
        local = val(parse(read("common/scripted_effects/nw_ger_kingdoms.txt")), "nwb_local_settlement")
        self.assertTrue(any(n.key == "nwa_armistice" for n in walk(local)))
        self.assertFalse(any(n.key == "nwa_victory" for n in walk(local)))
        national = val(entries("scripted_effects"), "nwa_victory")
        self.assertEqual(flags(national, "idea"), {"nwa_shops", "nwa_ranks", "nwa_cut"})
        self.assertIn("nwa_survivor", flags(national, "set_country_flag"))
        self.assertIn("nwa_split_office", flags(national, "has_state_flag"))
        self.assertIn("nwa_partition", flags(national, "modifier"))

    def test_postwar_cabinets_do_not_repeat_prewar_ballots(self):
        for party in ("council", "kpd"):
            effects = [val(f, "completion_reward") for k, f in self.foci.items()
                       if k.startswith("NW_DE_p_" + party + "_")]
            fired = set().union(*(flags(fx, "id") for fx in effects))
            self.assertTrue({"nwrepair.5", "nwrepair.6"} <= fired)
        votes = set()
        for key, f in self.foci.items():
            reward = val(f, "completion_reward")
            for ballot, result in (("nwber.42", "nwrepair.7"), ("nwber.44", "nwrepair.8")):
                if ballot in flags(reward, "id"):
                    votes.add(key.split("_")[3])
                    self.assertIn("nw_parliament_active", flags(val(reward, "if"), "has_country_flag"))
                    self.assertIn(result, flags(val(reward, "else"), "id"))
        self.assertTrue({"nation", "spd", "peace", "kaiser"} <= votes)
        ev = vals(parse(read("events/nw_ger_recovery.txt")), "country_event")
        events = {val(e, "id"): e for e in ev}
        for number, flag in (("7", "nwb_confirmed"), ("8", "nwb_law")):
            options = vals(events["nwrepair." + number], "option")
            self.assertEqual(len(options), 2)
            for option in options:
                self.assertIn(flag, vals(option, "set_country_flag"))

    def test_foreign_replies_reach_the_sender(self):
        ev = vals(parse(read("events/nw_ger_parliament.txt")), "country_event")
        events = {val(e, "id"): e for e in ev}
        for num in (48, 49, 80, 81, 82, 83, 85, 86, 87, 88, 89, 90, 91, 92, 93, 98):
            reply = events[f"nwber.{num}"]
            self.assertFalse(any(n.key == "GER" or n.value == "GER" for n in walk(reply)), num)
        self.assertIn("FROM.FROM", {n.key for n in walk(events["nwber.86"])})

    def test_strasbourg_requires_a_national_mandate_and_a_limited_war(self):
        actions = entries("scripted_effects")
        self.assertIn("nwa_separate", flags(val(actions, "nwa_armistice"), "set_country_flag"))
        self.assertIn("nwa_separate", flags(val(actions, "nwa_victory"), "clr_country_flag"))
        excluded = vals(self.triggers["nwa_claimant"], "NOT")
        self.assertTrue(any(val(b, "has_country_flag") == "nwa_separate" for b in excluded))
        decision = val(val(entries("decisions"), "nwa_recovery"), "nwa_lorraine")
        self.assertIn("NW_GER_tree", flags(val(decision, "visible"), "has_focus_tree"))
        self.assertEqual(val(val(decision, "available"), "nwa_claimant"), "yes")
        branches = vals(val(actions, "nwa_handback"), "if")
        peace, = (b for b in branches if val(b, "white_peace") == "FRA")
        self.assertEqual(val(val(peace, "limit"), "has_country_flag"), "nwa_limited")
        self.assertEqual(val(val(peace, "limit"), "has_war_with"), "FRA")
        region, = (b for b in branches if val(b, "transfer_state") == "28")
        self.assertEqual(val(val(val(region, "limit"), "FRA"), "owns_state"), "28")
        hooks = val(parse(read("common/on_actions/nw_ger_september.txt")), "on_actions")
        for hook, condition, expected in (("on_daily", "is_fully_controlled_by", "ROOT"),
                                          ("on_capitulation", "tag", "FRA")):
            branch, = (b for b in vals(val(val(hooks, hook), "effect"), "if")
                       if "yes" in flags(b, "nwa_handback"))
            self.assertIn("nwa_limited", flags(branch, "has_country_flag"))
            self.assertIn(expected, flags(branch, condition))


    def test_intervention_withdraws_only_the_alsace_reserve(self):
        decisions = parse(read("common/decisions/nw_ger_september.txt"))
        sector = val(val(decisions, "nwb_fronts"), "nwb_sector_28")
        for gate in ("visible", "cancel_trigger"):
            self.assertIn("FRA", flags(val(sector, gate), "has_war_with"))
        self.assertEqual(val(val(sector, "cancel_effect"), "nwa_leave_alsace"), "yes")
        order = val(val(decisions, "nwb_alsace"), "nwb_alsace_attack")
        owner = val(val(val(order, "complete_effect"), "28"), "owner")
        self.assertEqual(val(owner, "nwa_leave_alsace"), "yes")
        withdraw = val(entries("scripted_effects"), "nwa_leave_alsace")
        branch = val(withdraw, "if")
        check = val(val(val(branch, "limit"), "28"), "has_dynamic_modifier")
        remove = val(val(branch, "28"), "remove_dynamic_modifier")
        self.assertEqual(val(check, "modifier"), "nwb_push")
        self.assertEqual(val(check, "scope"), val(remove, "scope"))
        self.assertEqual(val(remove, "modifier"), "nwb_push")
        self.assertEqual(val(branch, "clr_country_flag"), "nwb_busyfront")
