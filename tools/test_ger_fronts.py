"""Names, succession and command appointments are independent of party labels."""
from collections import Counter
from unittest import TestCase
import re

from validate_ger_parliament import ROOT, ballot, parse, read, val, vals, walk


class GermanFronts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fronts = parse(read('common/scripted_effects/nw_ger_fronts.txt'))
        cls.breakup = val(parse(read('common/scripted_effects/nw_ger_september.txt')), 'nwb_breakup')
        cls.keys = {n.value for n in walk(cls.breakup + val(cls.fronts, 'nwb_berlin_front'))
                    if n.key == 'set_country_flag' and n.value.startswith('nwb_front_')}

    def test_movements_are_not_party_labels(self):
        names = dict(re.findall(r'^ (\w+):\d* "([^"]+)"', read('localisation/russian/nw_ger_parliament_l_russian.yml'), re.M))
        actors = [item.value for item in walk(self.breakup) if item.key.startswith('event_target:nwc_')
                  and val(item.value, 'set_cosmetic_tag')]
        self.assertEqual(len(actors), 19)
        for actor in actors:
            tag = val(actor, 'set_cosmetic_tag')
            with self.subTest(tag=tag):
                self.assertEqual(names[tag], names[tag + '_DEF'])
                self.assertNotEqual(names[tag], names[val(val(actor, 'set_party_name'), 'long_name')])
                for size in ('', 'medium', 'small'):
                    base = ROOT / 'gfx' / 'flags' / size
                    suffix = val(val(actor, 'set_politics'), 'ruling_party')
                    self.assertEqual((base / (tag+'.tga')).read_bytes(), (base / (tag+'_'+suffix+'.tga')).read_bytes())

    def test_peacetime_colours(self):
        effect = val(self.fronts, 'nwb_peacetime_colours')
        self.assertEqual(len(self.keys), 20)
        for key in self.keys:
            tags = [val(n.value, 'set_cosmetic_tag') for n in effect
                    if ballot(val(n.value, 'limit'), Counter({key: True}))]
            side = key.removeprefix('nwb_front_')
            if side in ('bvp', 'rhein', 'city', 'polish', 'silesia'):
                self.assertEqual(tags, [])
                continue
            target = {'kpd': 'SOCIALIST', 'council': 'COUNCILS', 'spd': 'REPUBLIC', 'christ': 'REPUBLIC',
                      'peace': 'REPUBLIC', 'nation': 'REPUBLIC', 'court': 'CONSTITUTION', 'north': 'STAFF',
                      'dnvp': 'DIRECTORATE'}.get(side, side.upper())
            self.assertEqual(tags, ['NW_GER_' + target], side)
            for size in ('', 'medium', 'small'):
                base = ROOT / 'gfx' / 'flags' / size
                self.assertTrue((base / (tags[0] + '.tga')).is_file())
                flags = {'fvp': 2, 'centre': 3, 'dnvp': 4, 'farm': 7, 'westarp': 8, 'nlp': 9,
                         'union': 14, 'north': 17}
                if side in flags:
                    self.assertEqual((base / (tags[0]+'.tga')).read_bytes(),
                                     (base / f'NWC_{flags[side]}.tga').read_bytes())
                if target == 'CONSTITUTION':
                    self.assertEqual((base / 'NW_GER_CONSTITUTION.tga').read_bytes(), (base / 'GER_neutrality.tga').read_bytes())
        end = val(self.fronts, 'nwb_end_front')
        restore = next(i for i, n in enumerate(end) if val(n.value, 'nwb_peacetime_colours'))
        self.assertTrue(all(i > restore for i,n in enumerate(end) if n.key == 'clr_country_flag' and n.value in self.keys))
        succession = next(n.value for n in end if n.key == 'if' and any(v.key == 'nwb_course_soviet' for v in walk(n.value)))
        self.assertIn('nwb_dynamic_front', vals(val(val(succession,'limit'),'OR'), 'has_country_flag'))
        self.assertTrue(any(v.key == 'nwd_military' for v in walk(succession)))

    def test_unique_commands(self):
        setup = val(parse(read('common/scripted_effects/nw_ger_field_commands.txt')), 'nwb_field_command')
        keys, leaders, transfers = [], [], []
        for n in setup:
            group = n.value
            key = val(val(group, 'limit'), 'has_country_flag')
            keys.append(key)
            self.assertEqual(val(group, 'set_country_flag'), val(val(val(group,'limit'),'NOT'), 'has_country_flag'))
            self.assertEqual(len(vals(group, 'create_field_marshal')), 1)
            if key != 'nwb_front_court':
                self.assertTrue(vals(group, 'create_corps_commander'))
            leaders.extend(val(v.value, 'name') for v in group if v.key.startswith('create_'))
            transfers.extend(v.key for v in walk(group) if v.key and v.key.startswith('GER_') and val(v.value,'set_nationality'))
        self.assertCountEqual(keys, self.keys | {'nwb_front_saxony', 'nwb_front_wur'})
        self.assertEqual(len(leaders), len(set(leaders)))
        self.assertEqual(len(transfers), len(set(transfers)))
        for who in transfers:
            self.assertIn('recruit_character = ' + who, read('history/general/nw_service.txt'))

    def test_ger_is_reserved_for_german_contenders(self):
        regions = {5: "BAY", 6: "RHI", 10: "HSA", 16: "WPL", 18: "SLP"}
        effects = parse(read("common/scripted_effects/nw_ger_september.txt"))
        switches = {v.key for v in walk(val(effects, "nwb_separatist_choice"))
                    if isinstance(v.value, list) and val(v.value, "change_tag_from") == "GER"}
        self.assertEqual(switches, set(regions.values()) - {"SLP"})
        self.assertNotIn("create_dynamic_country", read("common/scripted_effects/nw_ger_kingdoms.txt"))
        guard, = [val(n, "limit") for n in vals(val(self.breakup, "if"), "if")
                  if val(n, "set_country_flag") == "nwb_choose_front"]
        self.assertEqual(val(guard, "is_ai"), "no")
        self.assertEqual(val(val(val(self.breakup, "if"), "limit"), "tag"), "GER")
        setup = val(self.breakup, "if")
        gates = {}
        for branch in vals(setup, "if"):
            front = next((node for node in branch if node.key.startswith("event_target:nwc_")), None)
            if not front:
                continue
            index = int(front.key.split("_")[-1])
            if index in regions:
                tag = regions[index]
                self.assertEqual(val(val(branch, tag), "save_global_event_target_as"), f"nwc_{index}")
                self.assertEqual(val(val(val(branch, "limit"), tag), "exists"), "no")
                self.assertNotIn("create_dynamic_country", [n.key for n in walk(branch)])
                self.assertEqual(val(front.value, "load_oob"), f"nw_ger_front_{index}")
                areas = {n.key for n in walk(branch) if n.key.isdigit() and val(n.value, "transfer_state_to") == tag}
                self.assertIn(val(val(front.value, "set_capital"), "state"), areas)
                if tag == "SLP":
                    self.assertEqual(areas, {"67", "762"})
                continue
            binding = val(branch, "if")
            with self.subTest(front=index):
                self.assertEqual(val(binding, "save_global_event_target_as"), f"nwc_{index}")
                self.assertEqual(val(binding, "set_country_flag"), "nwb_player_front")
                self.assertNotIn("create_dynamic_country", [n.key for n in walk(binding)])
                kept = {n.key for n in walk(binding) if n.key.isdigit()
                        and val(n.value, "set_state_flag") == "nwb_player_district"}
                moved = {n.key for n in walk(val(branch, "else")) if n.key.isdigit()
                         and val(n.value, "transfer_state_to") == front.key}
                self.assertEqual(kept, moved)
                self.assertIn(val(val(front.value, "set_capital"), "state"), kept)
                self.assertNotIn("64", kept)
                gates[index + 1] = val(binding, "limit")
        self.assertEqual(set(gates), set(range(1, 20)) - {i + 1 for i in regions})
        for player in (False, True):
            for choice in range(20):
                flags = Counter(nwb_choose_front=player, nwb_allegiance=choice)
                selected = [k for k, guard in gates.items() if ballot(guard, flags)]
                self.assertEqual(selected, [choice] if player and choice in gates else [])

    def test_preview_mandates_and_delayed_militia(self):
        effects = parse(read("common/scripted_effects/nw_ger_september.txt"))
        debug = val(parse(read("common/decisions/nw_ger_debug.txt")), "nwb_debug_war")
        start = val(val(val(debug, "nwb_debug_mandate"), "complete_effect"), "hidden_effect")
        order = [n.key for n in start]
        self.assertLess(order.index("nwb_all_lists"), order.index("if"))
        self.assertLess(order.index("nwp_reset_ger"), order.index("nwb_breakup"))
        choices = {val(val(n.value, "set_variable"), "nwb_allegiance"):
                   val(val(n.value, "limit"), "has_country_flag") for n in start
                   if n.key in ("if", "else_if")}
        militia = {val(val(n.value, "limit"), "has_country_flag"): val(n.value, "load_oob")
                   for n in val(effects, "nwb_player_muster") if n.key in ("if", "else_if")}
        self.assertEqual(len(choices), 18)
        self.assertEqual(len(militia), 14)
        for node in walk(self.breakup):
            if not node.key.startswith("event_target:nwc_"):
                continue
            index = int(node.key.split("_")[-1])
            flag = next(k for k in vals(node.value, "set_country_flag") if k.startswith("nwb_front_"))
            if index == 18:
                self.assertNotIn("19", choices)
                self.assertNotIn(flag, militia)
                continue
            self.assertEqual(choices[str(index+1)], flag.replace("nwb_", "nwp_ger_"))
            if index in (5, 6, 10, 16):
                self.assertNotIn(flag, militia)
                continue
            self.assertEqual(militia[flag], f"nw_ger_front_{index}")
            normal, = [n for n in vals(node.value, "if") if val(n, "load_oob")]
            self.assertEqual(val(normal, "load_oob"), militia[flag])
            self.assertEqual(val(val(val(normal, "limit"), "NOT"), "has_country_flag"), "nwb_player_front")
        cabinet = val(effects, "nwb_separate_cabinet")
        self.assertEqual(val(val(cabinet, "create_dynamic_country"), "save_global_event_target_as"), "nwb_berlin")
        self.assertEqual(val(val(cabinet, "event_target:nwb_berlin"), "nwb_berlin_front"), "yes")
        self.assertEqual(val(cabinet, "clear_global_event_target"), "nwb_berlin")
        succession = next(n.value for n in val(self.fronts, "nwb_end_front")
                          if val(n.value, "if") and val(val(n.value, "if"), "nwb_course_soviet"))
        limit = val(succession, "limit")
        self.assertIn("nwb_player_front", vals(val(limit, "OR"), "has_country_flag"))
        self.assertEqual(val(val(limit, "NOT"), "has_country_flag"), "nwb_berlin_command")
