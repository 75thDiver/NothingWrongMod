"""Bounded source-model tests for recipient selection; not a HOI4 emulator."""
import unittest
import re
from pathlib import Path
from pdx_source import atom, parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / 'common/on_actions/nw_russian_civil_war_capitulation.txt'
EVENTS = ROOT / 'events/nw_sov_civil_war_super_event.txt'
CW_START = ROOT / 'common/scripted_effects/nw_russian_civil_war.txt'
JOINT_TRIGGERS = ROOT / 'common/scripted_triggers/nw_new_russia_joint.txt'
INDEPENDENCE_MISSIONS = ROOT / 'common/decisions/nw_cw_independence.txt'


def has_term(nodes, key, expected=None):
    return any(
        node.key == key and (expected is None or atom(node.value) == expected)
        for node in walk(nodes)
    )


def find_nodes(nodes, key):
    return [node for node in walk(nodes) if node.key == key]


FRONT = ROOT / 'common/scripted_triggers/nw_cw_eastern_front.txt'
TRIGGERS = {n.key: n.value for n in parse(FRONT.read_text(encoding="utf-8-sig"))
            if n.key in ('nw_cw_border_partner', 'nw_cw_aligned_with_republic')}


class Model:
    def __init__(self, winner, overlords=None, eligible=(), participant=True, war=True, active=True, loser="LOS", existing=(), factions=None, enemies=(), capitulated=()):
        self.global_flags = set()
        self.ideas = {}
        self.completed = set()
        self.owned = set()
        self.winner = winner
        self.loser = loser
        self.existing = set(existing) | {winner, loser} | set(eligible) | set((overlords or {}).keys()) | set((overlords or {}).values())
        self.factions = factions or {}
        self.enemies = {frozenset(pair) for pair in enemies}
        self.overlords = overlords or {}
        self.capitulated = set(capitulated)
        self.flags = {loser: ({'nw_cw_participant', 'nw_cw_active'} if active else {'nw_cw_participant'}) if participant else set()}
        for tag in eligible:
            self.flags.setdefault(tag, set()).update({'nw_cw_annex_victor', 'nw_cw_active', 'nw_cw_participant'})
        self.flags.setdefault(winner, set()).add('nw_cw_active')
        self.war = war
        self.annexed = []

    def scope(self, key, current):
        return {'ROOT': self.loser, 'FROM': self.winner,
                'OVERLORD': self.overlords.get(current)}.get(key, key)

    def conditions(self, nodes, current):
        results = []
        for n in nodes:
            key, value = n.key, n.value
            if key in ('OR', 'AND', 'NOT'):
                bits = [self.conditions([item], current) for item in value]
                results.append(any(bits) if key == 'OR' else not any(bits) if key == 'NOT' else all(bits))
            elif key in TRIGGERS and value in ('yes', 'no'):
                results.append(self.conditions(TRIGGERS[key], current) == (value == 'yes'))
            elif key == 'custom_trigger_tooltip':
                results.append(self.conditions([item for item in value if item.key != 'tooltip'], current))
            elif key == 'has_global_flag':
                results.append(value in self.global_flags)
            elif key == 'owns_state':
                results.append((current, value) in self.owned)
            elif key == 'has_completed_focus':
                results.append((current, value) in self.completed)
            elif key == 'is_in_faction':
                results.append((current in self.factions) == (value == 'yes'))
            elif key == 'is_ally_with':
                other = self.scope(value, current)
                results.append((current in self.factions and self.factions.get(current) == self.factions.get(other))
                               or self.overlords.get(current) == other or self.overlords.get(other) == current)
            elif key == 'has_country_flag':
                results.append(value in self.flags.get(current, set()))
            elif key == 'is_faction_leader':
                results.append(False)
            elif key == 'exists':
                results.append((current in self.existing) == (value == 'yes'))
            elif key == 'has_capitulated':
                results.append((current in self.capitulated) == (value == 'yes'))
            elif key == 'any_enemy_country':
                enemy = self.winner if current == self.loser else self.loser
                results.append(self.war and self.conditions(value, enemy))
            elif key == 'has_war_with':
                other = self.scope(value, current)
                results.append(frozenset((current, other)) in self.enemies or (self.war and other == self.loser and (current == self.winner or current in self.overlords.values())))
            elif key == 'is_subject':
                results.append((current in self.overlords) == (value == 'yes'))
            elif key == 'is_subject_of':
                results.append(self.overlords.get(current) == self.scope(value, current))
            elif key == 'is_in_faction_with':
                other = self.scope(value, current)
                results.append(current in self.factions and self.factions.get(current) == self.factions.get(other))
            elif key == 'tag':
                results.append(current == self.scope(value, current))
            elif isinstance(value, list) and (re.fullmatch(r'[A-Z0-9]{3}|ROOT|FROM|OVERLORD', key)
                                              or key.startswith('event_target:')):
                results.append(self.conditions(value, self.scope(key, current)))
            else:
                raise AssertionError('Unsupported condition: ' + str(key))
        return all(results)

    def effects(self, nodes, current=None):
        if current is None:
            current = self.loser
        taken = False
        for n in nodes:
            if n.key in ('if', 'else_if', 'else'):
                if n.key == 'if':
                    taken = False
                if not taken and (n.key == 'else' or self.conditions(val(n.value, 'limit', []), current)):
                    self.effects([x for x in n.value if x.key != 'limit'], current)
                    taken = True
            elif n.key == 'set_country_flag':
                self.flags.setdefault(current, set()).add(n.value)
            elif n.key == 'clr_country_flag':
                self.flags.setdefault(current, set()).discard(n.value)
            elif n.key == 'remove_ideas':
                self.ideas.setdefault(current, set()).discard(n.value)
            elif n.key == 'add_ideas':
                self.ideas.setdefault(current, set()).add(n.value)
            elif n.key == 'annex_country':
                self.annexed.append((current, self.scope(val(n.value, 'target'), current)))
            elif n.key == 'log':
                pass
            elif isinstance(n.value, list) and re.fullmatch(r'[A-Z0-9]{3}|ROOT|FROM|OVERLORD', n.key):
                self.effects(n.value, self.scope(n.key, current))
            else:
                raise AssertionError('Unsupported effect: ' + str(n.key))

    def run(self):
        hook = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_capitulation')
        self.effects(val(hook, 'effect'))
        return self.annexed


class RecipientTests(unittest.TestCase):
    def test_claimant_on_victor_side_receives_the_entire_defeated_country(self):
        cases = [
            dict(winner='SOV', loser='BLF', existing=('BLW',), factions={'SOV':'NEW', 'BLW':'NEW'}, expected='BLW'),
            dict(winner='SOV', loser='BLW', existing=('BLF',), factions={'SOV':'NEW', 'BLF':'NEW'}, expected='BLF'),
            dict(winner='AFS', loser='DNR', existing=('DON',), overlords={'DON':'AFS'}, expected='DON'),
            dict(winner='ROY', loser='DNR', existing=('DON',), overlords={'DON':'AFS'}, factions={'ROY':'WHITE', 'AFS':'WHITE'}, expected='DON'),
            dict(winner='KUB', loser='DNR', existing=('DON',), overlords={'DON':'AFS', 'KUB':'AFS'}, expected='DON'),
            dict(winner='SOV', loser='DON', existing=('DNR',), factions={'SOV':'NEW', 'DNR':'NEW'}, expected='DNR'),
            dict(winner='KAZ', loser='KIR', existing=('KAZ',), expected='KAZ'),
        ]
        for case in cases:
            expected = case.pop('expected')
            with self.subTest(case=case):
                self.assertEqual(Model(**case).run(), [(expected, case['loser'])])

    def test_united_don_spirit_goes_only_to_the_recipient(self):
        for victor, defeated in [('DNR', 'DON'), ('DON', 'DNR')]:
            model = Model('SOV', loser=defeated, existing=(victor,), factions={'SOV': 'NEW', victor: 'NEW'})
            model.ideas[victor] = {'nw_don_divided_' + victor.lower()}
            self.assertEqual(model.run(), [(victor, defeated)])
            self.assertEqual(model.ideas, {victor: {'nw_don_united'}})

    def test_absent_or_hostile_claimant_falls_back_to_special_victor(self):
        self.assertEqual(Model('SOV', loser='BLF', eligible=('SOV',)).run(), [('SOV','BLF')])
        self.assertEqual(Model('SOV', loser='BLF', eligible=('SOV',), existing=('BLW',), factions={'SOV':'NEW','BLW':'NEW'}, enemies=(('SOV','BLW'),)).run(), [('SOV','BLF')])
        self.assertEqual(Model('SOV', loser='KIR', eligible=('SOV',), existing=('KAZ',), enemies=(('SOV','KAZ'),)).run(), [('SOV','KIR')])

    def test_four_independent_victors_without_faction_leadership(self):
        for tag in ('SOV', 'ROY', 'RSB', 'AFS'):
            with self.subTest(tag=tag):
                self.assertEqual(Model(tag, eligible=(tag,)).run(), [(tag, 'LOS')])

    def test_direct_puppet_victory_goes_to_eligible_overlord(self):
        self.assertEqual(Model('DON', {'DON': 'AFS'}, ('AFS',)).run(), [('AFS', 'LOS')])
        self.assertEqual(Model('KUB', {'KUB': 'AFS'}, ('AFS',)).run(), [('AFS', 'LOS')])

    def test_special_regime_that_is_a_subject_does_not_take_land_itself(self):
        self.assertEqual(Model('RSB', {'RSB': 'SOV'}, ('RSB', 'SOV')).run(), [('SOV', 'LOS')])
        self.assertEqual(Model('AFS', {'AFS': 'GER'}, ('AFS',)).run(), [])

    def test_known_akv_don_afs_chain(self):
        self.assertEqual(Model('AKV', {'AKV': 'DON', 'DON': 'AFS'}, ('AFS',)).run(), [('AFS', 'LOS')])

    def test_unrelated_multilevel_chain_does_not_get_special_rule(self):
        self.assertEqual(Model('ABC', {'ABC': 'DON', 'DON': 'AFS'}, ('AFS',)).run(), [])

    def test_unrelated_winner_loser_and_peace_are_ignored(self):
        self.assertEqual(Model('GER', eligible=('SOV',)).run(), [])
        self.assertEqual(Model('SOV', eligible=('SOV',), participant=False).run(), [])
        self.assertEqual(Model('SOV', eligible=('SOV',), war=False).run(), [])
        self.assertEqual(Model('SOV', eligible=('SOV',), active=False).run(), [])

    def test_daily_cleanup_preserves_active_front_and_excludes_later_war(self):
        hook = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_daily')
        # Model only the lifecycle rule. Other daily actions operate on missions, BOP and units.
        cleanup, = [node for node in val(hook, 'effect') if node.key == 'if'
                    and val(node.value, 'clr_country_flag') == 'nw_cw_active']
        model = Model('SOV', eligible=('SOV',))
        model.effects([cleanup])
        self.assertIn('nw_cw_active', model.flags['LOS'])
        model.war = False
        model.effects([cleanup])
        self.assertNotIn('nw_cw_active', model.flags['LOS'])
        model.war = True
        self.assertEqual(model.run(), [])

    def test_border_partner_uses_live_alliance_and_former_member_rules(self):
        for member, faction, subject, enemy, fallen, expected in (
                (False, 'NEW', None, False, False, True),
                (False, None, 'SOV', False, False, True),
                (True, None, None, False, False, True),
                (True, 'OTHER', None, False, False, False),
                (True, None, 'GER', False, False, False),
                (False, 'NEW', None, False, True, False),
                (True, None, None, True, False, False),
                (False, None, None, False, False, False)):
            with self.subTest(case=(member, faction, subject, enemy, fallen)):
                model = Model('SOV', existing=('DNR',), factions={'SOV': 'NEW'},
                              enemies=[('DNR','SOV')] if enemy else (),
                              capitulated=['DNR'] if fallen else ())
                if faction:
                    model.factions['DNR'] = faction
                if subject:
                    model.overlords['DNR'] = subject
                if member:
                    model.flags['DNR'] = {'nw_cw_former_new_russia_member'}
                self.assertEqual(model.conditions(parse('nw_cw_border_partner = yes'), 'DNR'), expected)

    def test_global_end_flag_and_unknown_conditions(self):
        model = Model('SOV')
        end = parse('has_global_flag = nw_russian_cw_ended')
        self.assertFalse(model.conditions(end, 'SOV'))
        model.global_flags.add('nw_russian_cw_ended')
        self.assertTrue(model.conditions(end, 'SOV'))
        for test in ('unmodelled = yes', 'unmodelled = { tag = SOV }'):
            with self.assertRaisesRegex(AssertionError, 'Unsupported condition'):
                model.conditions(parse(test), 'SOV')

    def test_repeated_callback_is_idempotent(self):
        model = Model('RSB', eligible=('RSB',))
        model.run()
        self.assertEqual(model.run(), [('RSB', 'LOS')])


class PolandFinlandTests(unittest.TestCase):
    def setUp(self):
        self.hook = val(val(parse(HOOK.read_text(encoding='utf-8')), 'on_actions'), 'on_capitulation')
        self.hook_effect = val(self.hook, 'effect')

    def settlement_branch(self, tag):
        return next(
            node.value for node in walk(self.hook_effect)
            if node.key in ('if', 'else_if')
            and atom(val(val(node.value, 'limit', []), 'tag')) == tag
            and has_term(val(node.value, 'limit', []), 'has_country_flag', 'nw_rus_war_started')
            and has_term(node.value, 'set_country_flag', 'nw_cw_capitulation_annexed')
        )

    def test_poland_and_finland_share_new_russia_victory_conditions(self):
        for tag in ('POL', 'FIN'):
            with self.subTest(tag=tag):
                branch = self.settlement_branch(tag)
                conditions = val(branch, 'limit')
                self.assertTrue(has_term(val(conditions, 'SOV'), 'has_country_flag', 'nw_rus_war_started'))
                self.assertTrue(has_term(val(conditions, 'FROM'), 'is_in_faction_with', 'SOV'))
                self.assertFalse(has_term(branch, 'annex_country'))
        poland = self.settlement_branch('POL')
        self.assertEqual(val(poland, 'set_cosmetic_tag'), 'NW_POLISH_PEOPLES_REPUBLIC')
        self.assertEqual(val(val(poland, 'SOV'), 'puppet'), 'ROOT')

    def test_polish_territorial_uprising_and_puppet_have_separate_leaders(self):
        initializer = val(parse(CW_START.read_text(encoding='utf-8')), 'nw_rus_civil_war_start')
        uprising = val(val(val(initializer, 'if'), 'POL'), 'if')
        self.assertTrue(has_term(val(uprising, 'limit'), 'has_country_flag', 'nw_crown_treaty_signed'))
        self.assertEqual(val(uprising, 'nw_crown_switch_tree'), 'yes')
        roster = val(parse((ROOT / 'history/general/nw_civilian_roster.txt').read_text()), 'POL')
        for person in ('nw_pol_pilsudski', 'nw_pol_provisional_committee'):
            self.assertIn(person, vals(roster, 'recruit_character'))
        self.assertTrue(has_term(uprising, 'character', 'nw_pol_pilsudski'))
        self.assertTrue(has_term(uprising, 'add_country_leader_role'))
        self.assertEqual(val(uprising, 'promote_character'), 'nw_pol_pilsudski')

        settlement = self.settlement_branch('POL')
        self.assertTrue(has_term(settlement, 'character', 'nw_pol_provisional_committee'))
        role_index, role = next(
            (i, val(n.value, 'add_country_leader_role'))
            for i, n in enumerate(settlement)
            if n.key == 'if' and val(n.value, 'add_country_leader_role')
        )
        self.assertEqual(val(role, 'character'), 'nw_pol_provisional_committee')
        self.assertEqual(val(settlement, 'promote_character'), 'nw_pol_provisional_committee')
        order = [node.key for node in settlement]
        self.assertLess(order.index('SOV'), role_index)
        self.assertLess(role_index, order.index('promote_character'))

    def test_finland_queues_one_settlement_after_the_capitulation_tick(self):
        finland = self.settlement_branch('FIN')
        soviet = val(finland, 'SOV')
        event = val(soviet, 'country_event')
        self.assertEqual(val(event, 'id'), 'nw_russian_cw.6')
        self.assertEqual(val(event, 'hours'), '1')
        self.assertEqual(val(val(finland, 'every_owned_state'), 'set_state_flag'), 'nw_fin_settlement_state')
        self.assertEqual(val(soviet, 'set_country_flag'), 'nw_fin_settlement_pending')
        self.assertFalse(has_term(finland, 'puppet'))
        self.assertTrue(has_term(self.hook_effect, 'has_country_flag', 'nw_cw_capitulation_annexed'))
        self.assertLess(
            [node.key for node in finland].index('set_country_flag'),
            [node.key for node in finland].index('SOV'),
        )

    def test_finnish_surrender_closes_wars_before_delayed_puppet(self):
        finland = self.settlement_branch('FIN')
        order = [node.key for node in finland]
        self.assertLess(order.index('every_owned_state'), order.index('FROM'))
        self.assertLess(order.index('every_enemy_country'), order.index('SOV'))
        self.assertEqual(val(val(finland, 'FROM'), 'white_peace'), 'FIN')
        enemies = val(finland, 'every_enemy_country')
        self.assertEqual(val(val(enemies, 'limit'), 'has_war_with'), 'FIN')
        self.assertEqual(val(val(enemies, 'limit'), 'has_country_flag'), 'nw_cw_participant')
        self.assertEqual(val(enemies, 'white_peace'), 'FIN')

    def test_finnish_settlement_recovers_only_marked_states_before_puppeting(self):
        events = parse(EVENTS.read_text(encoding='utf-8'))
        event = next(node.value for node in events if node.key == 'country_event' and val(node.value, 'id') == 'nw_russian_cw.6')
        self.assertEqual(val(event, 'hidden'), 'yes')
        self.assertEqual(val(val(event, 'trigger'), 'has_country_flag'), 'nw_fin_settlement_pending')
        actions = val(event, 'immediate')
        self.assertEqual([node.key for node in actions], ['clr_country_flag', 'every_state', 'if'])
        self.assertEqual(val(actions, 'clr_country_flag'), 'nw_fin_settlement_pending')
        states = val(actions, 'every_state')
        self.assertEqual(val(val(states, 'limit'), 'has_state_flag'), 'nw_fin_settlement_state')
        self.assertEqual(val(states, 'clr_state_flag'), 'nw_fin_settlement_state')
        recover_owner, recover_control = [node.value for node in states if node.key == 'if']
        self.assertEqual(val(val(recover_owner, 'limit'), 'is_owned_by'), 'ROOT')
        self.assertEqual(val(recover_owner, 'set_state_owner_to'), 'FIN')
        self.assertEqual(val(val(recover_control, 'limit'), 'is_owned_by'), 'FIN')
        provinces = val(recover_control, 'set_state_province_controller')
        self.assertEqual(val(provinces, 'controller'), 'FIN')
        controllers = val(val(provinces, 'limit'), 'OR')
        self.assertEqual([(node.key, node.value) for node in controllers], [('tag', 'ROOT'), ('is_in_faction_with', 'ROOT')])
        puppet = val(actions, 'if')
        self.assertEqual(val(val(puppet, 'FIN'), 'set_cosmetic_tag'), 'NW_FINNISH_FEDERATION')
        self.assertEqual(val(puppet, 'puppet'), 'FIN')

    def test_polish_capitulation_queues_one_offer_for_an_independent_finland(self):
        candidates = [
            node for node in find_nodes(self.hook_effect, 'if')
            if atom(val(val(node.value, 'limit', []), 'tag')) == 'POL'
            and val(node.value, 'FIN') is not None
        ]
        self.assertTrue(candidates, 'missing Poland capitulation dispatch')
        fin_scope = val(candidates[0].value, 'FIN', [])
        self.assertTrue(has_term(fin_scope, 'set_country_flag', 'nw_fin_white_offer_fired'))
        event_nodes = find_nodes(fin_scope, 'country_event')
        self.assertTrue(any(atom(val(node.value, 'id')) == 'nw_russian_cw.4' for node in event_nodes))

    def test_finland_offer_can_make_white_peace_and_join_white_movement(self):
        events = parse(EVENTS.read_text(encoding='utf-8'))
        event = next(
            node for node in find_nodes(events, 'country_event')
            if atom(val(node.value, 'id')) == 'nw_russian_cw.4'
        )
        options = find_nodes(event.value, 'option')
        self.assertTrue(has_term(event.value, 'is_triggered_only', 'yes'))
        accept = next(node for node in options if atom(val(node.value, 'name')) == 'nw_russian_cw.4.a')
        decline = next(node for node in options if atom(val(node.value, 'name')) == 'nw_russian_cw.4.b')
        self.assertTrue(has_term(accept.value, 'white_peace'))
        self.assertTrue(has_term(accept.value, 'add_to_faction'))
        self.assertFalse(has_term(decline.value, 'white_peace'))
        self.assertFalse(has_term(decline.value, 'add_to_faction'))


class SettlementRegressionTests(unittest.TestCase):
    def test_astrakhan_claim_uses_kalmykia_or_the_republic_after_allied_victory(self):
        hook = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_capitulation')
        branch = next(
            node.value for node in walk(val(hook, 'effect'))
            if node.key == 'else_if' and val(val(node.value, 'limit', []), 'tag') == 'AKV'
        )
        cases = (
            ('DNR', {'SOV': 'NR', 'DNR': 'NR', 'KAL': 'NR'}, (), (), 'KAL'),
            ('DNR', {'SOV': 'NR', 'DNR': 'NR'}, (), (), 'SOV'),
            ('DNR', {'SOV': 'NR', 'DNR': 'NR', 'KAL': 'NR'}, ('KAL',), (), 'SOV'),
            ('DNR', {'SOV': 'NR', 'DNR': 'NR', 'KAL': 'NR'}, (), (('KAL', 'DNR'),), 'SOV'),
            ('KAL', {}, (), (), 'KAL'),
            ('AFS', {}, (), (), None),
        )
        for winner, factions, capitulated, enemies, recipient in cases:
            with self.subTest(winner=winner, factions=factions, capitulated=capitulated, enemies=enemies):
                model = Model(winner, loser='AKV', existing=('SOV', *factions), factions=factions,
                              capitulated=capitulated, enemies=enemies)
                model.flags['SOV'] = {'nw_rus_war_started'}
                if model.conditions(val(branch, 'limit'), 'AKV'):
                    model.effects([node for node in branch if node.key != 'limit'])
                self.assertEqual(model.annexed, [(recipient, 'AKV')] if recipient else [])

    def test_republican_victory_requires_peace_and_no_independent_white_remnant(self):
        gate = val(parse(JOINT_TRIGGERS.read_text()), 'nw_cw_republic_can_conclude')
        displays = {val(block, 'tooltip'): block for block in vals(gate, 'custom_trigger_tooltip')}
        self.assertEqual(val(displays['nw_cw_republic_at_peace_tt'], 'has_war'), 'no')
        self.assertEqual(val(gate, 'has_capitulated'), 'no')
        remnants = val(val(displays['nw_cw_white_defeated_tt'], 'NOT'), 'any_country')
        self.assertEqual(val(remnants, 'exists'), 'yes')
        self.assertEqual(val(remnants, 'has_country_flag'), 'nw_cw_white')
        self.assertEqual(val(val(remnants, 'NOT'), 'is_subject_of'), 'SOV')
        self.assertFalse(has_term(remnants, 'has_capitulated'))
        hook = val(parse(HOOK.read_text()), 'on_actions')
        daily = val(val(hook, 'on_daily_SOV'), 'effect')
        victory = next(block for block in vals(daily, 'if') if has_term(block, 'nw_cw_republic_can_conclude', 'yes'))
        self.assertEqual(val(victory, 'set_global_flag'), 'nw_russian_cw_ended')
        self.assertTrue(has_term(victory, 'set_global_flag', 'nw_republic_victory_announced'))

    def test_independence_timeout_preserves_the_ottoman_and_armenian_turkish_wars(self):
        triggers = parse(JOINT_TRIGGERS.read_text())
        opponent = val(triggers, 'nw_cw_independence_opponent')
        self.assertEqual(val(opponent, 'has_war_with'), 'PREV')
        self.assertEqual(val(opponent, 'has_country_flag'), 'nw_cw_participant')
        self.assertEqual(val(val(opponent, 'NOT'), 'tag'), 'TUR')
        anatolia = val(opponent, 'if')
        separatists = val(val(val(anatolia, 'limit'), 'PREV'), 'OR')
        self.assertEqual(set(vals(separatists, 'tag')), {'ARM', 'TRP'})
        self.assertEqual(set(vals(val(anatolia, 'NOT'), 'tag')), {'ARM', 'TRP'})
        russian_side = val(anatolia, 'OR')
        self.assertEqual(val(russian_side, 'tag'), 'SOV')
        self.assertEqual(val(russian_side, 'has_country_flag'), 'nw_cw_white')
        self.assertEqual(val(russian_side, 'is_ally_with'), 'SOV')
        mission = val(val(parse(INDEPENDENCE_MISSIONS.read_text()), 'nw_cw_independence_category'),
                      'nw_cw_hold_for_independence')
        self.assertEqual(val(mission, 'days_mission_timeout'), '365')
        self.assertEqual(val(mission, 'fire_only_once'), 'yes')
        timeout = next(block for block in vals(val(mission, 'timeout_effect'), 'if')
                       if val(val(block, 'limit'), 'nw_cw_can_fight_for_independence') == 'yes')
        self.assertEqual(val(val(timeout, 'limit'), 'nw_cw_can_fight_for_independence'), 'yes')
        enemies = val(timeout, 'every_enemy_country')
        self.assertEqual(val(val(enemies, 'limit'), 'nw_cw_independence_opponent'), 'yes')
        self.assertEqual(val(val(enemies, 'ROOT'), 'white_peace'), 'PREV')

        hook = val(parse(HOOK.read_text()), 'on_actions')
        daily = val(val(hook, 'on_daily_SOV'), 'effect')
        migration = next(block for block in vals(daily, 'if') if has_term(block, 'nw_cw_mark_roles', 'yes'))
        already_fighting = val(val(migration, 'if'), 'every_country')
        rules = val(already_fighting, 'limit')
        self.assertEqual(val(val(rules, 'has_country_flag'), 'days'), '365')
        self.assertEqual(val(rules, 'has_war_with'), 'SOV')
        self.assertEqual(val(val(already_fighting, 'add_days_mission_timeout'), 'days'), '-364')

    def test_white_camp_annexes_descendants_before_overlords(self):
        effects = parse(CW_START.read_text())
        snapshot = val(effects, 'nw_cw_collect_subject_tree')
        expand = val(snapshot, 'while_loop_effect')
        self.assertTrue(has_term(expand, 'is_subject_of', 'PREV'))
        self.assertTrue(has_term(expand, 'add_to_temp_variable'))
        settlement = val(effects, 'nw_cw_annex_afs_camp')
        self.assertEqual(val(val(settlement, 'AFS'), 'nw_cw_collect_subject_tree'), 'yes')
        consume = val(settlement, 'for_loop_effect')
        self.assertEqual(val(consume, 'start'), 'nw_subject_last')
        self.assertEqual(val(consume, 'end'), '0')
        self.assertEqual(val(consume, 'add'), '-1')
        self.assertTrue(has_term(consume, 'target', 'event_target:nw_cw_annex_subject'))
        hook = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_capitulation')
        self.assertTrue(has_term(val(hook, 'effect'), 'nw_cw_annex_afs_camp', 'yes'))

    def test_ottoman_settlement_precedes_generic_annexation_rules_and_limits_van(self):
        hook = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_capitulation')
        first = val(val(hook, 'effect'), 'if')
        self.assertEqual(val(val(first, 'limit'), 'tag'), 'TRP')
        self.assertEqual(val(val(val(first, 'limit'), 'FROM'), 'tag'), 'TUR')
        self.assertFalse(has_term(val(first, 'limit'), 'has_country_flag', 'nw_cw_independence_secured'))
        van = val(val(first, '800'), 'if')
        self.assertEqual(val(val(van, 'TUR'), 'transfer_state'), '800')
        self.assertTrue(has_term(val(van, 'limit'), 'is_fully_controlled_by', 'TUR'))
        self.assertTrue(has_term(val(van, 'limit'), 'is_owned_by', 'ARM'))
        settlement = val(val(first, 'TUR'), 'annex_country')
        self.assertEqual(val(settlement, 'target'), 'ROOT')

    def test_eastern_uprisings_use_only_their_own_state_and_existing_enemy(self):
        tree_file = ROOT / 'common/national_focus/nw_sov.txt'
        focuses = val(parse(tree_file.read_text(encoding='utf-8-sig')), 'focus_tree')
        by_id = {val(focus, 'id'): focus for focus in vals(focuses, 'focus')}
        triggers = parse((ROOT / 'common/scripted_triggers/nw_cw_eastern_front.txt').read_text())
        for name, province, rebel, enemy in (
            ('turkestan', '584', 'TRK', 'TMS'),
            ('baikal', '564', 'BYA', 'RSB'),
            ('sakha', '574', 'YAK', 'RSB'),
        ):
            with self.subTest(name=name):
                focus = by_id[f'NW_SOV_{name}_uprising']
                condition = f'nw_cw_can_raise_{name}'
                self.assertEqual(val(val(focus, 'available'), condition), 'yes')
                reward = val(val(focus, 'completion_reward'), 'if')
                self.assertEqual(val(val(reward, 'limit'), condition), 'yes')
                country = val(val(reward, 'hidden_effect'), rebel)
                self.assertEqual(val(country, 'transfer_state'), province)
                self.assertEqual(val(val(val(country, 'if'), 'declare_war_on'), 'target'), enemy)
                rules = val(triggers, condition)
                self.assertEqual(val(val(rules, rebel), 'exists'), 'no')
                self.assertEqual(val(val(rules, enemy), 'has_war_with'), 'SOV')
                self.assertEqual(val(val(rules, province), 'is_fully_controlled_by'), enemy)
                self.assertEqual(val(val(rules, province), 'is_capital'), 'no')
        self.assertTrue(all(
            has_term(val(by_id[f'NW_SOV_{name}_uprising'], 'completion_reward'),
                     'nw_cw_make_republican_dominion', 'yes')
            for name in ('turkestan', 'baikal', 'sakha')
        ))

    def test_congress_gathers_territorial_routes_before_the_eagle(self):
        focuses = val(parse((ROOT / 'common/national_focus/nw_sov.txt').read_text(encoding='utf-8-sig')), 'focus_tree')
        by_id = {val(focus, 'id'): focus for focus in vals(focuses, 'focus')}

        def requirements(focus_id):
            return {
                frozenset(value.removeprefix('NW_SOV_') for value in vals(group, 'focus'))
                for group in vals(by_id[focus_id], 'prerequisite')
            }

        self.assertEqual(requirements('NW_RP_eagle'), {frozenset(('revolutionary_congress',))})
        self.assertEqual(requirements('NW_SOV_revolutionary_congress'), {
            frozenset(('turkestan_uprising', 'central_partition', 'central_union')),
            frozenset(('sakha_uprising', 'baikal_uprising', 'mongolian_talks')),
            frozenset(('karelian_republic', 'finnish_common_cause', 'finnish_sea')),
            frozenset(('baltic_question', 'united_baltics')),
            frozenset(('three_peoples_treaty', 'ataturk_treaty')),
            frozenset(('caucasus_fate', 'don_caucasus')),
            frozenset(('bialystok_belarus', 'bialystok_nonrecognition')),
            frozenset(('ukrainian_crimea', 'independent_crimea', 'russian_harbour')),
        })
        self.assertNotIn('NW_SOV_front_delegates', by_id)
        self.assertEqual(requirements('NW_SOV_eastern_reserves'), {frozenset(('funeral_uprising',))})
        for focus_id in ('NW_SOV_don_kuban', 'NW_SOV_two_southern_peoples'):
            self.assertEqual(requirements(focus_id), {frozenset(('steppe_republics',))})

    def test_ataturk_treaty_sends_both_replies_and_keeps_the_ottomans_out(self):
        theatre_events = vals(parse((ROOT / 'events/nw_cw_theatres.txt').read_text()), 'country_event')
        events = {val(event, 'id'): event for event in theatre_events}
        options = {val(option, 'name'): option for option in vals(events['nw_theatres.11'], 'option')}
        accept = val(options['nw_theatres.11.a'], 'if')
        self.assertTrue(has_term(accept, 'id', 'nw_theatres.20'))
        self.assertTrue(has_term(accept, 'add_to_faction', 'TRP'))
        self.assertEqual(val(val(val(accept, 'TCF'), 'annex_country'), 'target'), 'ARM')
        self.assertTrue(has_term(val(accept, '800'), 'transfer_state_to', 'TRP'))
        peace = val(accept, 'every_enemy_country')
        self.assertEqual(val(val(peace, 'limit'), 'nw_cw_aligned_with_republic'), 'yes')
        self.assertFalse(has_term(accept, 'white_peace', 'TUR'))
        self.assertTrue(has_term(options['nw_theatres.11.b'], 'id', 'nw_theatres.21'))
        for request, accepted, declined in (
            (1, 20, 21), (2, 20, 21), (5, 20, 14), (6, 42, 43),
            (8, 20, 21), (9, 16, 13), (10, 17, 12), (15, 18, 12),
        ):
            with self.subTest(request=request):
                self.assertTrue(has_term(events[f'nw_theatres.{request}'], 'id', f'nw_theatres.{accepted}'))
                self.assertTrue(has_term(events[f'nw_theatres.{request}'], 'id', f'nw_theatres.{declined}'))

    def test_named_proposals_dispatch_and_timeout_from_the_russian_daily_hook(self):
        file = ROOT / 'common/scripted_effects/nw_cw_territorial_offers.txt'
        offers = val(parse(file.read_text()), 'nw_cw_update_territorial_offers')
        sov_daily = val(val(parse(HOOK.read_text()), 'on_actions'), 'on_daily_SOV')
        self.assertTrue(has_term(sov_daily, 'nw_cw_update_territorial_offers', 'yes'))
        for tag, flag, focus, request, fallback in (
            ('KIR', 'kir', 'NW_SOV_central_union', 9, 13),
            ('BLW', 'baltic', 'NW_SOV_united_baltics', 10, 12),
        ):
            with self.subTest(tag=tag):
                self.assertTrue(has_term(offers, 'has_completed_focus', focus))
                self.assertTrue(has_term(offers, 'set_country_flag', f'nw_cw_{flag}_offer_waiting'))
                self.assertTrue(has_term(offers, 'id', f'nw_theatres.{request}'))
                self.assertTrue(has_term(offers, 'id', f'nw_theatres.{fallback}'))

    def test_border_treaties_keep_abkhazia_out_of_the_don_union(self):
        border_effects = ROOT / 'common/scripted_effects/nw_cw_border_settlements.txt'
        effects = parse(border_effects.read_text())
        accession = val(effects, 'nw_cw_caucasus_accession')
        don = val(accession, 'if')
        self.assertEqual(val(val(don, 'limit'), 'tag'), 'NCR')
        self.assertEqual(val(val(don, 'DNR'), 'set_cosmetic_tag'), 'NW_DON_CAUCASUS_UNION')
        federal = val(val(accession, 'else'), 'TCF')
        self.assertEqual(val(federal, 'set_cosmetic_tag'), 'NW_CAUCASUS_FEDERATION')
        refusal = val(val(effects, 'nw_cw_caucasus_refusal'), 'if')
        self.assertTrue(any(has_term(branch, 'target', 'NCR') for branch in vals(refusal, 'if')))
        self.assertTrue(has_term(val(refusal, 'else'), 'target', 'ABK'))

    def test_postwar_formation_integrates_nested_subjects_without_dissolving_later_alliances(self):
        postwar = ROOT / 'common/scripted_effects/nw_republic_postwar.txt'
        integration = val(parse(postwar.read_text()), 'nw_rp_integrate_subjects')
        self.assertEqual(val(integration, 'nw_cw_collect_subject_tree'), 'yes')
        sweep = val(integration, 'for_loop_effect')
        self.assertEqual(val(sweep, 'end'), '1')
        self.assertEqual(val(sweep, 'add'), '-1')
        self.assertEqual(val(sweep, 'start'), 'nw_rp_subject_last')
        self.assertEqual(val(sweep, 'compare'), 'greater_than_or_equals')
        self.assertEqual(val(sweep, 'value'), 'nw_rp_subject_index')
        member = 'var:nw_subject_tree^nw_rp_subject_index'
        step = val(sweep, 'if')
        self.assertEqual(val(val(val(step, 'limit'), member), 'exists'), 'yes')
        scope = val(step, member)
        self.assertEqual(val(scope, 'nw_nr_transfer_federal_command'), 'yes')
        self.assertEqual(val(scope, 'save_event_target_as'), 'nw_rp_annex_subject')
        self.assertLess([n.key for n in scope].index('nw_nr_transfer_federal_command'),
                        [n.key for n in scope].index('save_event_target_as'))
        self.assertLess([n.key for n in step].index(member), [n.key for n in step].index('annex_country'))
        annex, = vals(step, 'annex_country')
        self.assertEqual(val(annex, 'target'), 'event_target:' + val(scope, 'save_event_target_as'))
        self.assertEqual(val(annex, 'transfer_troops'), 'yes')
        border = ROOT / 'common/scripted_effects/nw_cw_border_settlements.txt'
        dissolve = val(val(parse(border.read_text()), 'nw_cw_dissolve_new_russia'), 'if')
        self.assertTrue(has_term(val(dissolve, 'limit'), 'has_country_flag', 'nw_cw_leads_new_russia'))
        self.assertEqual(val(dissolve, 'dismantle_faction'), 'yes')

    def test_bialystok_agreement_only_disables_transfer_on_belarusian_acceptance(self):
        file = ROOT / 'common/scripted_effects/nw_cw_polish_peasant_union.txt'
        effects = parse(file.read_text())
        rising = val(effects, 'nw_cw_open_polish_union')
        self.assertTrue(has_term(rising, 'save_global_event_target_as', 'nw_cw_polish_union'))
        self.assertFalse(has_term(rising, 'set_country_flag', 'nw_cw_bialystok_no_recognition'))
        treaty = val(effects, 'nw_cw_belarus_renounces_bialystok')
        self.assertEqual(val(treaty, 'remove_ideas'), 'nw_blr_battle_bialystok')
        self.assertTrue(has_term(treaty, 'set_country_flag', 'nw_cw_bialystok_no_recognition'))
        events = vals(parse((ROOT / 'events/nw_cw_theatres.txt').read_text()), 'country_event')
        decision = next(event for event in events if val(event, 'id') == 'nw_theatres.33')
        accept, reject = vals(decision, 'option')
        self.assertEqual(val(accept, 'nw_cw_belarus_renounces_bialystok'), 'yes')
        self.assertIsNone(val(reject, 'nw_cw_belarus_renounces_bialystok'))
        hook = val(val(val(parse(HOOK.read_text()), 'on_actions'), 'on_capitulation'), 'effect')
        transfer = next(node.value for node in walk(hook) if node.key == 'if' and has_term(node.value, 'transfer_state', '97'))
        self.assertTrue(has_term(val(val(transfer, 'limit'), 'SOV'), 'has_country_flag', 'nw_cw_bialystok_no_recognition'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
