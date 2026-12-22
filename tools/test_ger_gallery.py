"""Reproduce the three German debug menus with the real focus conditions."""
from collections import Counter
from copy import deepcopy
from unittest import TestCase

from validate_ger_parliament import ballot, german_views, parse, read, val, vals, walk


class Gallery(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.menu = val(parse(read("common/decisions/nw_fleet.txt")), "nwp_gallery")
        cls.cards = parse(read("common/scripted_effects/nw_ger_preview.txt"))
        cls.reset = val(parse(read("common/scripted_effects/nw_fleet.txt")), "nwp_reset_ger")
        cls.tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")

    def test_lists_match_campaign(self):
        ordinary = german_views(self.tree)
        winners = german_views(self.tree, postwar=True)
        offices = set(winners) - {"start", "budget"} - {k for k in winners if k.startswith("front_")}
        peaceful = set("kaiser staff uspd spd fvp centre dnvp farm westarp nlp".split())
        fronts = {k for k in ordinary if k.startswith("front_")} - {"front_silesia"}
        for mode, expected in (("peace", peaceful), ("war", fronts), ("after", offices)):
            change = val(val(self.menu, "nwp_list_" + mode), "complete_effect")
            flags = Counter(vals(change, "set_country_flag"))
            self.assertTrue({"nwp_list_war", "nwp_list_after"} <= set(vals(change, "clr_country_flag")))
            seen = Counter()
            for item in self.menu:
                if not item.key.startswith(("nwp_open_ger_", "nwp_post_")):
                    continue
                visible = deepcopy(val(item.value, "visible"))
                self.assertEqual(val(visible, "tag"), "GER")
                self.assertEqual(val(visible, "has_focus_tree"), "NW_GER_tree")
                tests = [n for n in walk(visible) if n.key == "has_cosmetic_tag"]
                # Before a card is opened there is no active gallery tag.
                for test in tests:
                    test.key = "has_country_flag"
                if not ballot([n for n in visible if n.key not in ("tag", "has_focus_tree")], flags):
                    continue
                effects = val(item.value, "complete_effect")
                self.assertEqual(effects[0].key, "nwp_reset_ger")
                self.assertEqual(effects[-1].key, "mark_focus_tree_layout_dirty")
                chosen = vals(effects, "set_country_flag")
                self.assertEqual(chosen[0], "nwp_ger_active")
                self.assertTrue(set(chosen) <= set(vals(self.reset, "clr_country_flag")))
                key = chosen[1].removeprefix("nwp_ger_")
                seen[key] += 1
                with self.subTest(mode=mode, path=key):
                    state = flags + Counter(chosen)
                    actual = sorted(val(f, "id") for f in vals(self.tree, "focus")
                                    if ballot(val(f, "allow_branch", []), state))
                    self.assertEqual(actual, (winners if mode == "after" else ordinary)[key])
            self.assertEqual(seen, Counter(expected) + Counter(union=int(mode == "after")))

    def test_winners_and_regency(self):
        front = val(parse(read("common/scripted_effects/nw_ger_fronts.txt")), "nwb_peacetime_colours")
        for rule in front:
            for marker in walk(val(rule.value, "limit")):
                if marker.key != "has_country_flag":
                    continue
                name = marker.value.removeprefix("nwb_front_")
                path = {"north": "staff", "court": "kaiser"}.get(name, name)
                effect = "nwp_ger_win_directorate" if path == "dnvp" else "nwp_ger_show_" + path
                card = val(val(self.cards, effect), "hidden_effect")
                self.assertEqual(val(val(card, "if", card), "set_cosmetic_tag"),
                                 val(rule.value, "set_cosmetic_tag"), name)
        for key, card, tag in (("directorate", "war_dnvp", "NW_GER_DIRECTORATE"),
                               ("regency", "union", "NW_GER_REGENCY")):
            button = val(val(self.menu, "nwp_post_" + key), "complete_effect")
            self.assertEqual(val(button, "nwp_ger_win_" + key), "yes")
            shown = val(val(self.cards, "nwp_ger_win_" + key), "hidden_effect")
            self.assertEqual(val(shown, "nwp_ger_card_" + card), "yes")
            self.assertEqual(val(shown, "set_cosmetic_tag"), tag)
            self.assertIsNone(val(shown, "add_ideas"))


    def test_live_debug_controls_are_separate_from_previews(self):
        from preview_super_event_fonts import russian_text
        labels = russian_text()
        debug = parse(read("common/decisions/nw_ger_debug.txt"))
        groups = parse(read("common/decisions/categories/nw_ger_debug.txt"))
        guard = val(parse(read("common/scripted_triggers/nw_ger_debug.txt")), "nwb_debug_cabinet")
        self.assertEqual({group.key for group in debug}, {"nwb_debug_party", "nwb_debug_war"})
        self.assertEqual(sum(len(group.value) for group in debug), 28)
        for group in debug:
            visible = val(val(groups, group.key), "visible")
            gate = guard if val(visible, "nwb_debug_cabinet") == "yes" else visible
            self.assertEqual(val(gate, "tag"), "GER")
            self.assertEqual(val(gate, "is_debug"), "yes")
            self.assertEqual(val(gate, "is_ai"), "no")
            for action in group.value:
                with self.subTest(decision=action.key):
                    self.assertTrue(labels.get(action.key))
                    self.assertTrue(val(action.value, "complete_effect"))
                    self.assertEqual(val(val(action.value, "ai_will_do"), "factor"), "0")
                    self.assertEqual(val(action.value, "cost"), "0")
                    self.assertIsNone(val(self.menu, action.key))
