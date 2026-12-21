"""Reichstag accounting and the campaign's event tooltips."""
from collections import Counter
from decimal import Decimal
from itertools import product
import re
import unittest

from pdx_source import parse, val, vals, walk
from validate_ger_parliament import read


def source(kind, part):
    return parse(read(f"common/{kind}/nw_ger_{part}.txt"))


def events(part):
    records = vals(parse(read(f"events/nw_ger_{part}.txt")), "country_event")
    return {val(e, "id"): e for e in records}


class ReichstagLaws(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bills = source("scripted_effects", "bills")
        cls.refresh = val(cls.bills, "nwb_update_laws")
        cls.paid = val(source("scripted_effects", "parliament"), "nwb_paid")

    def test_scoped_duration_and_expiry(self):
        expected = dict(yards=365, insurance=365, rail=180, mine=120, ports=120,
                        shift=90, post=90, strike=60)
        found = {}
        for root in (self.paid, val(self.bills, "nwb_enact"), events("bills")["nwbills.2"]):
            for node in walk(root):
                if not isinstance(node.value, list):
                    continue
                for flag in vals(node.value, "set_country_flag"):
                    if not isinstance(flag, list) or not val(flag, "flag").startswith("nwb_act_"):
                        continue
                    self.assertEqual(val(flag, "value"), "1")
                    days = int(val(flag, "days"))
                    found[val(flag, "flag")[8:]] = days
                    self.assertIn(days, [int(val(e, "days")) for e in vals(node.value, "country_event")
                                         if val(e, "id") == "nwbills.4"])
        self.assertEqual(found, expected)
        expiry = events("bills")["nwbills.4"]
        self.assertEqual(val(val(expiry, "immediate"), "nwb_update_laws"), "yes")

    def test_all_temporary_law_combinations(self):
        spirit = val(source("dynamic_modifiers", "session"), "nwb_laws")
        keys = ("goods", "stability", "output", "speed", "ships", "power")
        reset = {v[0].key: v[0].value for v in vals(self.refresh, "set_variable")}
        self.assertEqual(reset, {"nwb_law_" + k: "0" for k in keys})
        self.assertEqual({e.value for e in spirit if e.key not in ("icon", "enable", "custom_modifier_tooltip")},
                         set(reset))
        for bits in product((0, 1), repeat=8):
            yard, insurance, strike, rail, shift, mine, ports, post = bits
            active = {"nwb_act_" + k for k, on in zip(
                "yards insurance strike rail shift mine ports post".split(), bits) if on}
            totals = Counter()
            for block in vals(self.refresh, "if"):
                if val(val(block, "limit"), "has_country_flag") in active:
                    for assignment in vals(block, "add_to_variable"):
                        totals[val(assignment, "var")] += Decimal(val(assignment, "value")) * 100
            self.assertEqual([totals["nwb_law_" + k] for k in keys],
                             [5*yard + 2*mine, 5*insurance - 3*shift + 3*mine,
                              8*shift - 10*strike, 5*rail, 7*ports, 20*post], bits)

    def test_one_off_entries_cannot_replay_on_refresh(self):
        finish = val(self.bills, "nwb_finish_reading")
        passed, = [v for v in vals(finish, "if") if val(v, "nwb_enact")]
        self.assertEqual(val(val(val(passed, "limit"), "check_variable"), "nwb_outcome"), "1")
        for root in (self.refresh, val(self.bills, "nwb_open_ledger")):
            self.assertFalse({"nwb_enact", "nwb_paid", "add_stability", "add_political_power",
                              "army_experience", "add_building_construction"} & {n.key for n in walk(root)})
        for effect, account in (("army_experience", "xp"), ("add_stability", "base"),
                                ("add_political_power", "pp")):
            ledger = "nwb_once_" + account
            nodes = list(walk(val(self.bills, "nwb_enact")))
            self.assertCountEqual([n.value for n in nodes if n.key == effect],
                                  [val(n.value, "value") for n in nodes if n.key == "add_to_variable"
                                   and val(n.value, "var") == ledger])

    def test_split_rolls_stay_in_immediate(self):
        parliament = events("parliament")
        for index in (2, 5, 8, 17, 27, 43):
            event = parliament["nwber." + str(index)]
            rolls = vals(val(val(event, "immediate"), "hidden_effect"), "random")
            self.assertEqual([val(r, "chance") for r in rolls], ["50"] * (3 if index == 27 else 1))
            for option in vals(event, "option"):
                self.assertIn(f"nwb_split_{index}_tt", vals(option, "custom_effect_tooltip"))
                self.assertNotIn("random", {n.key for n in walk(option)})

    def test_petition_stories_and_plain_text(self):
        requests = source("scripted_localisation", "session")
        story = next(e.value for e in requests if val(e.value, "name") == "GetNwbPetitionStory")
        keys = {val(e, "localization_key") for e in vals(story, "text")}
        self.assertEqual(keys, {f"nwb_appeal_{i}" for i in range(1, 18)})
        text = read("localisation/russian/nw_ger_session_l_russian.yml")
        self.assertEqual(len(set(re.findall(r'^ nwb_appeal_\d+:0 "(.*)"', text, re.M))), 17)
        bills = read("localisation/russian/nw_ger_bills_l_russian.yml")
        self.assertNotRegex(bills, r"(?m)^ nwb_Plain_\d+:.*[%§]")
