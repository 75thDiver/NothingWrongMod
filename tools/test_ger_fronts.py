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
            if side in ('bvp', 'rhein', 'city', 'polish'):
                self.assertEqual(tags, [])
                continue
            target = {'kpd': 'SOCIALIST', 'council': 'COUNCILS', 'spd': 'REPUBLIC', 'christ': 'REPUBLIC',
                      'peace': 'REPUBLIC', 'nation': 'REPUBLIC', 'court': 'CONSTITUTION', 'north': 'STAFF'}.get(side, side.upper())
            self.assertEqual(tags, ['NW_GER_' + target], side)
            for size in ('', 'medium', 'small'):
                base = ROOT / 'gfx' / 'flags' / size
                self.assertTrue((base / (tags[0] + '.tga')).is_file())
                flags = {'fvp': 2, 'centre': 3, 'dnvp': 4, 'farm': 7, 'westarp': 8, 'nlp': 9,
                         'union': 14, 'north': 17, 'silesia': 18}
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
