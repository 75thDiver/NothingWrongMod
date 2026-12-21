"""Wilhelm's election, parliamentary contract and foreign settlements."""
from collections import Counter
from itertools import product
from unittest import TestCase

from validate_ger_parliament import assignments, ballot, parse, read, val, vals, walk


def source(folder):
    return parse(read(f"common/{folder}/nw_hohenzollern.txt"))


def execute(nodes, state):
    """Integer/flag subset used in the forecast, recount and seat assignments."""
    for node in nodes:
        body = node.value
        if node.key == "if":
            if ballot(val(body, "limit"), state):
                execute(body, state)
        elif node.key == "set_variable":
            assignment, = body
            number = assignment.value
            state[assignment.key] = int(number) if number.lstrip("-").isdigit() else state[number]
        elif node.key == "add_to_variable":
            number = val(body, "value")
            state[val(body, "var")] += int(number) if number.lstrip("-").isdigit() else state[number]
        elif node.key == "set_country_flag":
            state[body] = True
        elif node.key not in ("limit", "clr_country_flag", "nw_recount", "nwb_division"):
            raise AssertionError(node.key)


class Hohenzollern(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = source("scripted_effects")
        cls.conditions = source("scripted_triggers")
        cls.parliament = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
        cls.initial = assignments(val(cls.parliament, "nw_ger_init"), "nw_seat_")
        cls.names = ("kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ "
                     "council peace union nation").split()

    def seats(self, splits):
        seats = self.initial.copy()
        for name in splits:
            seats.update(assignments(val(self.parliament, "nwb_split_" + name), "nw_seat_"))
        state = Counter(seats)
        for i, count in Counter(seats.values()).items():
            state["nw_" + self.names[i - 1]] = count
        return state

    def assert_map(self, state):
        seats = Counter(state["nw_seat_" + str(i)] for i in range(1, 398))
        self.assertNotIn(0, seats)
        self.assertEqual(sum(state["nw_" + name] for name in self.names), 397)
        for i, name in enumerate(self.names, 1):
            self.assertEqual(seats[i], state["nw_" + name], name)

    def test_forecast_does_not_move_seats_and_no_pair_can_win(self):
        coalitions = ("centre", "dnvp", "nlp")
        outcomes = set()
        for splits in (["nlp"], ["nlp", "farm", "rhein", "nation", "christ", "council"],
                       self.names[5:]):
            seed = self.seats(splits)
            for x, y, *bits in product(("", "schools", "parish"), ("", "grain", "landlords"),
                                      *[(False, True)] * 4):
                state = seed.copy()
                for key in [x, y] + [k for k, on in zip(("ports", "shops", "unions", "press"), bits) if on]:
                    if key:
                        state["nwh_" + key] = True
                execute(val(self.fx, "nwh_forecast"), state)
                self.assert_map(state)
                projected = [state["nwh_" + p] for p in coalitions]
                execute(val(self.fx, "nwh_count"), state)
                before = state.copy()
                execute(val(self.fx, "nwh_count"), state)
                self.assertEqual(before, state)
                self.assert_map(state)
                self.assertEqual(projected, [state["nw_" + p] for p in coalitions])
                execute(val(self.fx, "nwh_forecast"), state)
                total = sum(projected)
                pair = total - min(projected)
                self.assertEqual(state["nwh_total"], total)
                self.assertEqual(ballot(val(self.conditions, "nwh_balance"), state), total >= 199 > pair)
                outcomes.add((total >= 199, pair >= 199))
        self.assertEqual(outcomes, {(False, False), (True, False), (True, True)})

    def test_guide_stops_at_the_first_working_majority(self):
        for bits in product((False, True), repeat=4):
            splits = [k for k, yes in zip(("bvp", "rhein", "christ", "farm"), bits) if yes]
            with self.subTest(splits=splits):
                state = self.seats(["nlp", *splits])
                for decision in ("ports", "shops", "unions", "parish", "grain", "press"):
                    state["nwh_" + decision] = True
                    execute(val(self.fx, "nwh_forecast"), state)
                    if ballot(val(self.conditions, "nwh_balance"), state):
                        break
                parties = ("centre", "dnvp", "nlp")
                predicted = tuple(state["nwh_" + p] for p in parties)
                self.assertGreaterEqual(sum(predicted), 199)
                self.assertLess(sum(predicted) - min(predicted), 199)
                execute(val(self.fx, "nwh_count"), state)
                self.assert_map(state)
                self.assertEqual(predicted, tuple(state["nw_" + p] for p in parties))
                if splits == ["bvp", "christ", "farm"]:
                    self.assertEqual((decision, predicted), ("grain", (77, 78, 51)))

    def test_emergency_assembly_and_prohibition(self):
        state = self.seats(self.names[5:])
        state["nwb_all_lists"] = True
        for key in ("nwh_restore_ballot", "nwh_forecast", "nwh_ban"):
            execute(val(self.fx, key), state)
            self.assert_map(state)
        self.assertTrue(ballot(val(self.conditions, "nwh_balance"), state))
        self.assertEqual(state["nw_kpd"], 0)
        self.assertEqual(state["nw_council"], 17)

    def test_negotiations_and_major_bills(self):
        self.assertIn("nwh_kaiser", {n.key for n in walk(val(self.conditions, "nwh_can_direct"))})
        self.assertEqual({s for s in vals(val(self.fx, "nwh_form"), "set_country_flag")
                          if s.startswith("nw_coal_")}, {"nw_coal_nlp", "nw_coal_dnvp", "nw_coal_centre"})
        decisions = val(parse(read("common/decisions/nw_ger_parliament.txt")), "nw_ger_reichstag")
        self.assertEqual({d.key for d in decisions if any(n.key == "nwh_can_direct"
                          for n in walk(d.value))}, {"nwb_direct_for", "nwb_direct_against"})
        self.assertEqual(val(val(self.fx, "nwh_open_talks"), "nwb_talk"), None)
        self.assertIn("nwb_talk", vals(val(self.fx, "nwh_open_talks"), "clr_country_flag"))

    def test_targets_and_geographic_limits(self):
        eligibility = val(self.conditions, "nwh_eligible")
        self.assertEqual({val(g, "has_government") for g in vals(eligibility, "NOT")
                          if val(g, "has_government")}, {"communism", "fascism"})
        self.assertEqual(val(val(self.conditions, "nwh_invitable"), "nwh_eligible"), "yes")
        hook = val(val(source("on_actions"), "on_actions"), "on_state_control_changed")
        limits = val(val(val(hook, "effect"), "if"), "limit")
        self.assertEqual(val(val(limits, "FROM.FROM"), "is_owned_by"), "SOV")
        self.assertEqual(val(val(limits, "FROM.FROM"), "is_controlled_by"), "GER")
        self.assertEqual({val(n.value, "target") for n in walk(val(self.fx, "nwh_partition"))
                          if n.key == "puppet"}, {"UKR", "BLR", "LIT", "UBD"})
        self.assertEqual({val(n.value, "target") for n in walk(val(self.fx, "nwh_italian_claims"))
                          if n.key == "create_wargoal"}, {"LBV", "SPM", "PAP", "ITA"})

    def test_every_event_has_an_entry_and_localisation(self):
        events = vals(parse(read("events/nw_hohenzollern.txt")), "country_event")
        foci = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
        refs = {n.value for seq in [self.fx, source("decisions"), foci] + events
                for n in walk(seq) if n.key == "country_event" and isinstance(n.value, list)
                for n in n.value if n.key == "id" and n.value.startswith("nwhof.")}
        self.assertEqual(refs, {val(e, "id") for e in events})
        keys = {line.strip().split(":")[0] for line in
                read("localisation/russian/nw_hohenzollern_l_russian.yml").splitlines()}
        for event in events:
            if val(event, "hidden") == "yes":
                self.assertTrue(val(event, "immediate"))
                continue
            self.assertIn(val(event, "title"), keys)
            descriptions = vals(event, "desc")
            self.assertTrue(descriptions, val(event, "id"))
            for desc in descriptions:
                self.assertIn(val(desc, "text") if isinstance(desc, list) else desc, keys)
            for option in vals(event, "option"):
                self.assertIn(val(option, "name"), keys)

    def test_forks_are_centered(self):
        foci = vals(val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree"), "focus")
        kaiser = {val(f, "id"): f for f in foci if val(f, "id").startswith("NW_DE_p_kaiser_")}
        for key, focus in kaiser.items():
            parents = [k for g in vals(focus, "prerequisite") for k in vals(g, "focus")]
            if len(parents) > 1:
                columns = [int(val(kaiser[k], "x")) for k in parents]
                self.assertEqual(2 * int(val(focus, "x")), min(columns) + max(columns), key)
            self.assertNotIn("add_research_bonus", {n.key for n in walk(focus)})


    def test_frankfurt_and_interruption(self):
        target = val(self.conditions, "nwh_european_member")
        self.assertEqual(val(val(target, "capital_scope"), "is_on_continent"), "europe")
        self.assertEqual(val(target, "is_in_faction_with"), "GER")
        self.assertIn("nwh_east", [val(g, "has_country_flag") for g in vals(target, "NOT")])
        self.assertEqual(val(val(val(val(self.fx, "nwh_refusal"), "if"), "limit"),
                             "has_war_together_with"), "GER")
        self.assertEqual(val(val(self.fx, "nwh_crown"), "set_cosmetic_tag"), "GER_HRE")
        self.assertIn("nwb_abdication", [n.value for n in walk(val(self.fx, "nwh_crown"))
                                         if n.key == "has_country_flag"])
        events = vals(parse(read("events/nw_hohenzollern.txt")), "country_event")
        expel = next(e for e in events if val(e, "id") == "nwhof.27")
        steps = [n.key for n in walk(expel)]
        self.assertLess(steps.index("remove_from_faction"), steps.index("create_wargoal"))
        self.assertNotIn("declare_war_on", steps)
        self.assertNotIn("create_wargoal", [n.key for n in walk(val(self.fx, "nwh_refusal"))])
