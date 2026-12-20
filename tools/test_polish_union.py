"""Contracts for the three Polish administrations and the scripted armistices."""
from pathlib import Path
import unittest

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return parse((ROOT / path).read_text(encoding="utf-8-sig"))


def atoms(nodes, key):
    return [n.value for n in walk(nodes) if n.key == key and isinstance(n.value, str)]


class PolishUnion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.effects = read('common/scripted_effects/nw_polish_union.txt')
        cls.conditions = read('common/scripted_triggers/nw_polish_union.txt')
        cls.events = {val(e, "id"): e for e in vals(read("events/nw_polish_union.txt"), "country_event")}

    def test_timed_markers_are_nonzero(self):
        # A flag present in the save with value 0 does not pass
        # has_country_flag = name. This stalled the first live vote.
        keys = set()
        for file in ("common/scripted_effects/nw_polish_union.txt", "common/scripted_effects/nw_danube.txt",
                     "common/decisions/nw_polish_union.txt", "events/nw_polish_union.txt"):
            for node in walk(read(file)):
                if node.key not in ("set_country_flag", "set_global_flag") or isinstance(node.value, str):
                    continue
                if val(node.value, 'days'):
                    self.assertEqual(val(node.value, 'value'), '1')
                    keys.add(val(node.value, 'flag'))
        self.assertIn('nwpl_chair', keys)
        self.assertIn('nwpl_yes', keys)
        self.assertIn('nwpl_convened', keys)

    def test_lwow_break_and_peaceful_release_replace_only_the_vienna_cabinet(self):
        chair = val(self.effects, 'nwpl_lwow_cabinet')
        self.assertEqual(atoms(chair, 'has_country_leader_ideology'), ['nw_federal_monarchism'])
        self.assertEqual(atoms(chair, 'tag'), ['GAL'])
        self.assertEqual(atoms(chair, 'is_subject'), ['no'])
        self.assertEqual(atoms(val(self.effects, 'nwpl_break'), 'nwpl_lwow_cabinet'), ['yes'])
        self.assertEqual(atoms(read('events/nw_danube.txt'), 'nwpl_lwow_cabinet'), ['yes'])

    def test_danzig_cleanup_only_runs_when_a_city_modifier_exists(self):
        cleanup = val(read('common/scripted_effects/POL_scripted_effects.txt'), 'POL_remove_danzig_effect')
        self.assertEqual([n.key for n in cleanup], ['if'])
        gate = val(val(cleanup, 'if'), 'limit')
        self.assertEqual(atoms(gate, 'modifier'), ['international_city' + i for i in ('', '_2', '_3', '_4')])

    def test_independent_cabinet_has_its_own_event(self):
        tree = val(read('common/national_focus/nw_pol_free.txt'), 'focus_tree')
        warrant = next(f for f in vals(tree, 'focus') if val(f, 'id') == 'NW_POL_free_warrant')
        self.assertEqual(atoms(val(warrant, 'completion_reward'), 'id'), ['nwpol.22'])
        self.assertEqual(len(vals(self.events['nwpol.22'], 'option')), 2)
        self.assertNotIn('nw_crowns.41', atoms(tree, 'id'))

    def test_calendar(self):
        for file, key in [('cw_independence', 'nw_cw_hold_for_independence'), ('polish_union', 'nwpl_hold')]:
            decision = val(read('common/decisions/nw_' + file + '.txt')[0].value, key)
            self.assertEqual(val(decision, 'days_mission_timeout'), '365')
            self.assertEqual(val(decision, 'selectable_mission'), 'no')
            self.assertTrue(val(decision, 'cancel_effect'))
            end = val(decision, 'timeout_effect')
            if file == 'cw_independence':
                self.assertEqual(atoms(end, 'nwpl_withdraw'), ['yes'])
                self.assertEqual(atoms(end, 'set_country_flag'), ['nw_cw_independence_secured'])
            else:
                self.assertEqual(val(end, 'nwpl_armistice'), 'yes')

    def test_all_six_pairs_have_matching_withdrawals(self):
        aid = val(self.effects, 'nwpl_reinforce')
        end = val(self.effects, 'nwpl_withdraw')
        names = ('east', 'west', 'south')
        wars = {f'nwpl_war_{a}_{b}' for a in names for b in names if a != b}
        self.assertEqual({flag for flag in atoms(aid, 'set_country_flag') if flag.startswith('nwpl_war_')}, wars)
        self.assertEqual({flag for flag in atoms(end, 'clr_country_flag') if flag.startswith('nwpl_war_')}, wars)
        self.assertEqual(atoms(aid, 'single_target_only'), ['yes'] * 6)
        for block in (n.value for n in walk(end) if n.key == 'every_country'):
            self.assertIn(val(val(block, 'limit'), 'has_country_flag'), wars)
            self.assertEqual(atoms(block, 'white_peace'), ['event_target:nwpl_volunteer'])

    def test_join_uses_vanilla_relative_scopes(self):
        # The engine accepts saved event targets in the parser but did not
        # start an intervention with them in the January 1936 test.
        aid = val(self.effects, 'nwpl_reinforce')
        pairs = [n.value for n in walk(aid) if n.key == 'add_to_war']
        self.assertEqual(len(pairs), 6)
        self.assertFalse(any(n.key == 'declare_war_on' for n in walk(aid)))
        for join in pairs:
            self.assertEqual(val(join, 'targeted_alliance'), 'PREV.PREV')
            self.assertEqual(val(join, 'enemy'), 'PREV')
            self.assertEqual(val(join, 'single_target_only'), 'yes')
        self.assertEqual(atoms(val(self.effects, 'nwpl_armistice'), 'nwdc_check_release'), ['yes'])

    def test_dynamic_posen(self):
        start = val(self.effects, 'nwpl_posen_start')
        self.assertEqual(val(start, 'save_global_event_target_as'), 'nwpl_west')
        self.assertIn('nwpl_posen', atoms(val(self.conditions, 'nwpl_three'), 'has_country_flag'))
        success = val(self.effects, 'nwpl_armistice')
        self.assertIn('nwb_belligerent', atoms(success, 'clr_country_flag'))
        self.assertFalse(atoms(success, 'clr_global_flag'))
        self.assertEqual(atoms(success, 'nwb_end_front'), ['yes'])

    def test_human_precedence_and_no_forced_human_annexation(self):
        vote = val(val(self.effects, 'nwpl_invite'), 'if')
        candidates = [val(vote, 'if')] + vals(vote, 'else_if')
        self.assertEqual(len(candidates), 3)
        for case in candidates:
            self.assertEqual(atoms(val(case, 'limit'), 'is_ai'), ['no'])
            self.assertEqual(atoms(case, 'nwpl_open'), ['yes'])
        reject = vals(self.events['nwpol.11'], 'option')[1]
        alternatives = val(val(reject, 'trigger'), 'OR')
        self.assertEqual(val(alternatives, 'is_ai'), 'no')
        self.assertEqual(val(val(alternatives, 'event_target:nwpl_president'), 'is_ai'), 'yes')
        self.assertEqual(atoms(val(self.effects, 'nwpl_merge'), 'nwpl_ratification'), ['yes'])
        self.assertEqual(atoms(val(self.effects, 'nwpl_absorb'), 'has_country_flag'), ['nwpl_chair', 'nwpl_yes'])

    def test_programmes_are_visible_before_mandate(self):
        for file in ("pol", "pol_free"):
            tree = val(read(f"common/national_focus/nw_{file}.txt"), "focus_tree")
            nodes = vals(tree, "focus")
            mandates = [f for f in nodes if "_council_mandate_" in val(f, "id")]
            self.assertEqual(len(mandates), 4)
            for m in mandates:
                backer = f"nw_council_{file}_backs_{val(m, 'id').split('_')[-1]}"
                self.assertIn(backer, atoms(val(m, "completion_reward"), "set_country_flag"))
                self.assertNotIn(backer, atoms(val(m, "available", []), "has_country_flag"))
                self.assertTrue(val(m, "mutually_exclusive"))
            for f in nodes:
                if "_council_" in val(f, "id"):
                    self.assertIsNone(val(f, "allow_branch"), val(f, "id"))
