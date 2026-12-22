"""German private procurement. Exercise the scoped case effects without the game."""
from collections import Counter
import re
from unittest import TestCase

from pdx_source import atom, parse, val, vals, walk
from validate_ger_parliament import ballot, read


def source(path):
    return parse(read(path))


class Procurement(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = source("common/scripted_effects/nw_ger_concessions.txt")
        tree = val(source("common/national_focus/nw_ger.txt"), "focus_tree")
        cls.foci = {val(f, "id"): f for f in vals(tree, "focus")}

    def setUp(self):
        self.state = {"nwi_active": True}
        self.events = []

    def eligible(self, limit):
        def match(node):
            key, arg = node.key, node.value
            if key == "NOT":
                return not self.eligible(arg)
            if key == "nwi_active":
                return self.state[key] == (arg == "yes")
            if key == "has_variable":
                return arg in self.state
            if key == "has_completed_focus":
                return self.state.get(arg, False)
            if key == "has_dynamic_modifier":
                return self.state.get(val(arg, "modifier"), False)
            return ballot([node], Counter(self.state))
        return all(match(n) for n in limit)

    def run_effect(self, effect):
        # Only the small office state machine. Fail on any unmodelled effect.
        taken = False
        for node in val(self.fx, effect) if isinstance(effect, str) else effect:
            k, v = node.key, node.value
            if k in ("if", "else_if"):
                if k == "if":
                    taken = False
                if not taken and self.eligible(val(v, "limit")):
                    taken = True
                    self.run_effect(v)
            elif k in ("limit", "force_update_dynamic_modifier"):
                continue
            elif k in ("set_variable", "add_to_variable"):
                item, = v
                base = 0 if k == "set_variable" else self.state[item.key]
                self.state[item.key] = base + float(item.value)
            elif k in ("set_country_flag", "clr_country_flag"):
                self.state[v] = k == "set_country_flag"
            elif k in ("add_dynamic_modifier", "remove_dynamic_modifier"):
                name = val(v, "modifier")
                self.assertNotEqual(bool(self.state.get(name)), k == "add_dynamic_modifier")
                self.state[name] = k == "add_dynamic_modifier"
            elif k == "country_event":
                self.events.append(val(v, "id"))
            elif k == "nwi_rva_apply":
                self.run_effect(k)
            else:
                self.fail(k)

    def check_office(self, stage, delay=0, output=0, power=0):
        self.assertEqual(self.state["nwi_rva_stage"], stage)
        self.assertEqual(bool(self.state.get("nwi_rva_arrears")), bool(delay))
        for key, value in (("delay", delay), ("output", output), ("power", power)):
            self.assertEqual(self.state["nwi_rva_" + key], value)

    def test_quarterly_exposure_pause_and_prosecution(self):
        self.run_effect("nwi_rva_restore")
        self.run_effect("nwi_rva_quarterly")
        self.check_office(0)
        submit, = [n for n in val(self.fx, "nwi_complete_order")
                   if n.key == "if" and val(n.value, "set_country_flag") == "nwi_rva_statement"]
        for stage in (1, 2, 2):
            for _ in range(8):
                self.run_effect([submit])
            self.run_effect("nwi_rva_quarterly")
            self.check_office(stage, *([-.05] if stage == 1 else [-.10, -.05]))
        self.assertEqual(self.events, ["nwrva.2"])
        self.state["nwi_active"] = False
        self.run_effect("nwi_rva_apply")
        self.check_office(2)
        self.state["nwi_active"] = True
        self.run_effect("nwi_rva_restore")
        self.check_office(2, -.10, -.05)
        for _ in range(2):
            self.run_effect("nwi_rva_inquiry")
            self.run_effect("nwi_rva_quarterly")
            self.check_office(3, -.10, -.05, -.10)
        for _ in range(2):
            self.run_effect("nwi_rva_verdict")
            self.run_effect("nwi_rva_inquiry")
            self.run_effect("nwi_rva_quarterly")
            self.check_office(4)
        self.assertEqual(self.events, ["nwrva.2", "nwrva.3", "nwrva.4"])

    def test_legacy_focus_history_and_reentry(self):
        for insurance, trial, phase in [(False, False, 0), (True, False, 3), (True, True, 4)]:
            self.state = {"nwi_active": True, "NW_DE_free_industry_insurance": insurance,
                          "NW_DE_free_industry_audit": trial}
            for _ in range(2):
                self.run_effect("nwi_rva_restore")
                self.assertEqual(self.state["nwi_rva_stage"], phase)
                self.assertEqual(bool(self.state.get("nwi_rva_arrears")), phase == 3)
                self.assertFalse(self.events)

    def test_focus_gate_and_scheduled_effects(self):
        prefix = "NW_DE_free_industry_"
        def parents(key):
            return [val(g, "focus") for g in vals(self.foci[prefix + key], "prerequisite")]
        self.assertEqual(parents("audit"), [prefix + "insurance"])
        for branch in ("cement", "wheels", "factoring"):
            self.assertEqual(parents(branch), [prefix + "audit"])
        for key, effect in (("insurance", "nwi_rva_inquiry"), ("audit", "nwi_rva_verdict")):
            reward = val(self.foci[prefix + key], "completion_reward")
            self.assertEqual(val(val(reward, "hidden_effect"), effect), "yes")
        self.assertEqual(val(val(self.fx, "nwi_open_board"), "nwi_rva_restore"), "yes")
        self.assertEqual(val(val(self.fx, "nwi_close_board"), "nwi_rva_apply"), "yes")
        daily = source("common/on_actions/nw_ger_concessions.txt")
        quarter, = [n.value for n in walk(daily) if n.key == "if" and val(n.value, "nwi_issue_bonds")]
        self.assertEqual(val(quarter, "nwi_rva_quarterly"), "yes")
        self.assertNotIn("nwi_rva_verdict", [n.key for n in walk(val(self.fx, "nwi_restore_odds"))])

    def test_names_portraits_and_incident_reports(self):
        screen = val(source("common/scripted_guis/nw_ger_concessions.txt"), "scripted_gui")
        triggers = val(val(screen, "nwi_ledger"), "triggers")
        loc = read("localisation/russian/nw_ger_concessions_l_russian.yml")
        keys = set(re.findall(r"^ ([\w.]+):0 ", loc, re.M))
        definitions = vals(source("common/scripted_localisation/nw_ger_concessions.txt"), "defined_text")
        for stage in range(5):
            state = Counter(nwi_rva_stage=stage)
            for role in ("first", "second"):
                trigger = val(triggers, f"nwi_rva_{role}_visible")
                self.assertEqual(ballot(trigger, state), (role == "second") == (stage == 4))
            for name, result in (("Director", "luther" if stage == 4 else "brandt"),
                                 ("Report", f"report{stage}"), ("Notice", f"notice{stage}")):
                definition, = [d for d in definitions if val(d, "name") == "GetNwiRva" + name]
                text = next(t for t in vals(definition, "text") if ballot(val(t, "trigger", []), state))
                self.assertEqual(val(text, "localization_key"), "nwi_rva_" + result)
                self.assertIn("nwi_rva_" + result, keys)
        events = vals(source("events/nw_ger_concessions.txt"), "country_event")
        self.assertEqual({val(e, "id") for e in events}, {f"nwrva.{i}" for i in range(1, 5)})
        for e in events:
            for n in walk(e):
                if n.key in ("title", "desc", "name", "custom_effect_tooltip"):
                    self.assertIn(atom(n.value), keys)
