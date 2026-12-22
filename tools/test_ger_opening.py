"""Regression cases for the event-only German opening and cabinet preview."""
from collections import Counter
from itertools import product
from unittest import TestCase

from validate_ger_parliament import ballot, german_views, parse, read, val, vals, walk


def triggers(nodes, key):
    return {n.value for n in walk(nodes) if n.key == key and isinstance(n.value, str)}


class GermanOpening(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = {
            val(e, "id"): e
            for filename in ("nw_ger_parliament", "nw_session")
            for e in vals(parse(read(f"events/{filename}.txt")), "country_event")
        }
        cls.tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
        cls.fs = {val(f, "id"): f for f in vals(cls.tree, "focus")}

    def test_report_and_appointment_are_different_steps(self):
        actions = parse(read("common/on_actions/nw_ger_parliament.txt"))
        checks = [n.value for n in walk(actions) if n.key == "if"
                  and val(val(n.value, "country_event", []), "id") == "nw_session.1"]
        self.assertEqual(len(checks), 1)
        self.assertIn("nwb_report_sent", vals(checks[0], "set_country_flag"))
        gate = val(checks[0], "limit")
        for blocked in ("nwb_report_sent", "nwb_belligerent", "nwb_all_lists",
                        "nwb_settled", "nwb_intro_done"):
            flags = Counter(nwb_signed=True, nwb_committee_heard=True, nwb_kiel_heard=True)
            self.assertTrue(ballot(gate, flags))
            flags[blocked] = True
            self.assertFalse(ballot(gate, flags))
        options = lambda k: vals(self.events[k], "option")
        for start in options("nwber.1"):
            self.assertEqual([val(e, "days") for e in vals(start, "country_event")
                              if val(e, "id") == "nwber.40"], ["5"])
            signs = [start] if "nwb_signed" in vals(start, "set_country_flag") else options("nwber.13")
            if signs != [start]:
                self.assertIn("nwber.13", triggers(start, "id"))
            for answer, kiel, committee in product(signs, options("nwber.40"), options("nwber.3")):
                flags = Counter()
                for step in (answer, kiel, committee):
                    self.assertFalse(ballot(gate, flags))
                    flags.update(triggers(step, "set_country_flag"))
                self.assertTrue(ballot(gate, flags))
        for answer, key in zip(options("nw_session.1"), ("nwb_appointment", "nwb_talk"), strict=True):
            flags = triggers(answer, "set_country_flag")
            self.assertTrue({"nwb_intro_done", key, "nwb_amendment"} <= flags)
            self.assertNotIn("nwb_settled", flags)

    def test_no_premature_branch_and_one_cabinet(self):
        views = german_views(self.tree)
        self.assertEqual(0, len(views["start"]))
        self.assertEqual(views["start"], views["budget"])
        self.assertEqual(16, sum(not k.startswith("front_") for k in views) - 2)
        self.assertEqual(22, sum(k.startswith("front_") for k in views))
        self.assertEqual(views["start"], self.visible(Counter(
            nwb_budget=True, nwb_intro_done=True, nwb_signed=True, nwb_head=2, nwb_appointment=True)))
        effects = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
        for course in (e for e in effects if e.key.startswith("nwb_course_")):
            self.assertTrue({"nwb_intro_done", "nwb_settled"} <= set(vals(course.value, "set_country_flag")))
            self.assertEqual("yes", val(course.value, "mark_focus_tree_layout_dirty"))
        for key in ("nwber.201", "nwber.134", "nwber.142"):
            self.assertIn(key, self.events)
        decisions = read("common/decisions/nw_ger_parliament.txt")
        self.assertNotRegex(decisions, r"\bnwb_(?:form_\w+|kaiser)\s*=\s*yes")

    def visible(self, flags):
        shown = {k for k, f in self.fs.items() if ballot(val(f, "allow_branch", []), flags)}
        while True:
            keep = {k for k in shown if all(shown.intersection(vals(q, "focus"))
                                             for q in vals(self.fs[k], "prerequisite"))}
            if keep == shown:
                return sorted(keep)
            shown = keep

    def test_preview_reproduces_every_real_government_and_front(self):
        gallery = val(parse(read("common/decisions/nw_fleet.txt")), "nwp_gallery")
        views = german_views(self.tree)
        self.assertIsNone(val(gallery, "nwp_open_ger_front_silesia"))
        self.assertIn("NW_DE_war_silesia_open", views["front_silesia"])
        for key, expected in views.items():
            if key == "front_silesia":  # AI-only Polish ally
                continue
            if key in ("start", "budget"):
                continue
            with self.subTest(case=key):
                entry = val(gallery, "nwp_open_ger_" + key)
                effects = val(entry, "complete_effect")
                self.assertEqual(["nwp_reset_ger", "set_country_flag", "set_country_flag",
                                  "nwp_ger_show_" + key, "mark_focus_tree_layout_dirty"],
                                 [n.key for n in effects])
                flags = Counter(vals(effects, "set_country_flag"))
                self.assertEqual(self.visible(flags), expected)


    def test_preview_cards_match_party_front_and_ideology(self):
        preview = parse(read("common/scripted_effects/nw_ger_preview.txt"))
        parties = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
        fronts = parse(read("common/scripted_effects/nw_ger_september.txt"))
        tags = {val(n.value, "set_cosmetic_tag"): n.value for n in walk(fronts)
                if isinstance(n.value, list) and val(n.value, "set_cosmetic_tag")}
        groups = val(parse(read("common/ideologies/00_ideologies.txt")), "ideologies")
        created = {val(n.value, "name") for n in walk(preview) if n.key == "create_country_leader"}
        self.assertEqual({"nwp_gallery"}, created)
        removed = {val(n.value, "ideology") for n in walk(preview) if n.key == "remove_country_leader_role"}
        self.assertEqual(removed, {n.key.removeprefix("nwp_cast_") for n in preview if n.key.startswith("nwp_cast_")})
        self.assertNotIn("retire_country_leader", {n.key for n in walk(preview)})
        self.assertIsNone(val(preview, "nwp_ger_show_front_silesia"))
        for key in german_views(self.tree):
            if key == "front_silesia":
                continue
            if key in ("start", "budget"):
                continue
            with self.subTest(case=key):
                show = val(val(preview, "nwp_ger_show_" + key), "hidden_effect")
                person = {"staff": "north", "front_court": "regent", "front_dnvp": "war_dnvp"}.get(key, key.removeprefix("front_"))
                card = val(preview, "nwp_ger_card_" + person)
                self.assertEqual("yes", val(show, "nwp_ger_card_" + person))
                self.assertEqual("nwp_ger_snapshot", card[0].key)
                self.assertEqual("yes", val(card, "drop_cosmetic_tag"))
                label = val(show, "set_party_name", val(card, "set_party_name"))
                self.assertTrue(val(label, "name") and val(label, "long_name"))
                bodies = val(preview, "nwp_ger_dynasty") if person == "kaiser" else card
                casts = [val(preview, n.key) for n in walk(bodies) if n.key.startswith("nwp_cast_")]
                pictures = [val(val(n.value, "civilian"), "large") for n in walk(bodies) if n.key == "set_portraits"]
                self.assertTrue(casts and all(pictures))
                self.assertEqual(len(casts), len(pictures))
                for cast in casts:
                    group = val(val(cast, "set_politics"), "ruling_party")
                    self.assertEqual(group, val(label, "ideology"))
                    sub = val(val(val(cast, "else"), "create_country_leader"), "ideology")
                    self.assertIsNotNone(val(val(val(groups, group), "types"), sub))
                    role = val(val(val(cast, "if"), "var:nwp_actor"), "add_country_leader_role")
                    self.assertEqual(sub, val(val(role, "country_leader"), "ideology"))
                    self.assertEqual("yes", val(role, "promote_leader"))
                tag = val(show, "set_cosmetic_tag")
                if key.startswith("front_"):
                    self.assertTrue(tag)
                    if tag in tags:
                        real = tags[tag]
                        self.assertIn("nwb_" + key, vals(real, "set_country_flag"))
                        self.assertEqual(val(val(real, "create_country_leader"), "picture"), pictures[0])
                    else:
                        self.assertEqual({"front_court": "NW_GER_CROWN", "front_saxony": "NWC_land_1",
                                          "front_wur": "NWC_land_wur"}[key], tag)
                        continue
                elif key in ("kaiser", "staff", "uspd"):
                    self.assertEqual({"kaiser": "NW_GER_neutrality_party", "staff": "nwd_generals",
                                      "uspd": "nwg_uspd"}[key], val(label, "name"))
                    continue
                else:
                    real = val(parties, "nwb_form_" + key)
                    self.assertEqual(val(real, "set_cosmetic_tag"), tag)
                for field in ("name", "long_name", "ideology"):
                    self.assertEqual(val(val(real, "set_party_name"), field), val(label, field))

    def test_preview_is_reversible_and_only_changes_the_card(self):
        effects = parse(read("common/scripted_effects/nw_ger_preview.txt"))
        reset = val(parse(read("common/scripted_effects/nw_fleet.txt")), "nwp_reset_ger")
        self.assertEqual("yes", val(reset[0].value, "nwp_ger_restore"))
        self.assertEqual("nwp_ger_active", reset[1].value)
        restore = val(val(effects, "nwp_ger_restore"), "hidden_effect")
        saved = {val(val(n.value, "set_variable"), "nwp_saved_tag"): val(val(n.value, "limit"), "has_cosmetic_tag")
                 for n in val(effects, "nwp_ger_snapshot") if n.key in ("if", "else_if") and val(n.value, "set_variable")}
        restored = {val(val(val(n.value, "limit"), "check_variable"), "nwp_saved_tag"): val(n.value, "set_cosmetic_tag")
                    for n in restore if val(n.value, "set_cosmetic_tag")}
        self.assertEqual(saved, restored)
        self.assertTrue(triggers(effects, "set_cosmetic_tag") <= set(saved.values()))
        self.assertEqual("var:nwp_saved_group", val(val(restore, "set_politics"), "ruling_party"))
        self.assertEqual({"nwp_saved_tag", "nwp_saved_group", "nwp_saved_leader"}, set(vals(restore, "clear_variable")))
        for n in walk(effects):
            if n.key in {"set_country_flag", "clr_country_flag"}:
                self.assertEqual(n.value, "nwi_saved_crown")
                continue
            if n.key in {"add_ideas", "remove_ideas"}:
                self.assertEqual(n.value, "nwb_chancellor")
                continue
            self.assertFalse(n.key.startswith(("nwb_form_", "nwb_course_", "nwb_split_")))
            self.assertNotIn(n.key, {"country_event", "declare_war_on", "set_country_flag", "set_popularities",
                                     "elections_allowed", "add_ideas", "load_focus_tree", "transfer_state"})

    def test_wait_for_appointment_even_after_the_report(self):
        for state in (Counter(), Counter(nwb_intro_done=True, nwb_budget=True, nwb_head=2),
                      Counter(nwb_settled=True, nwb_budget=True)):
            self.assertEqual(self.visible(state), [])

    def test_cabinet_procurement(self):
        views = german_views(self.tree)
        for case, courses in {
            "kaiser": {"ord", "free"}, "westarp": {"ord", "free"},
            "farm": {"free"}, "nlp": {"free"}, "centre": {"free"}, "fvp": {"free"},
            "dnvp": {"ord"}, "union": {"ord"}, "staff": {"ord"},
        }.items():
            with self.subTest(case=case):
                plans = {k for k in views[case] if not k.startswith("NW_DE_p_")}
                self.assertIn("NW_DE_imperial_budget", plans)
                self.assertEqual({k.split("_")[2] for k in plans if k != "NW_DE_imperial_budget"}, courses)
                self.assertFalse(any(n.key == "create_wargoal" for k in plans for n in walk(self.fs[k])))
                for course in courses:
                    self.assertIn(f"NW_DE_{course}_end", plans)
        for group, cabinets in {
            "civic": ("peace", "nation"),
            "labour": ("spd", "kpd", "christ", "council", "uspd"),
        }.items():
            for case in cabinets:
                for sector in ("industry", "army", "sea", "sky", "credit"):
                    owner = case if sector == "credit" and group == "labour" else group
                    prefix = f"NW_DE_{sector}_"
                    plan = {k for k in views[case] if k.startswith(prefix)}
                    self.assertIn(prefix + owner + "_end", plan)
                    self.assertTrue(all(k.startswith(prefix + owner + "_") for k in plan))
                others = set(views[case]) - {k for k in views[case] if k.startswith("NW_DE_p_")}
                self.assertFalse(any(n.key == "create_wargoal" for k in others for n in walk(self.fs[k])))

    def test_only_the_september_verdict_appoints_a_government(self):
        events = vals(parse(read("events/nw_ger_bund.txt")), "country_event")
        verdict = next(e for e in events if val(e, "id") == "nwbound.20")
        options = vals(verdict, "option")
        peaceful = {"0", "2", "3", "4", "5", "8", "9", "10", "17"}
        self.assertEqual(len(options), len(peaceful))
        self.assertEqual(triggers(verdict, "nwd_candidate"), peaceful)
        for option in options:
            self.assertIn("nwb_sept_resolved", vals(option, "set_country_flag"))
        for e in [*events, *self.events.values()]:
            if e is verdict:
                continue
            for n in walk(e):
                self.assertFalse(n.key == "nwb_kaiser" or (n.key or "").startswith("nwb_form_"), val(e, "id"))

    def test_no_unexpanded_german_script_parameters(self):
        # Postern 1.20.2 stops loading the tree at the first literal PARTNER
        # argument. A balanced brace check alone does not catch that failure.
        for path in ("common/national_focus/nw_ger.txt", "common/national_focus/nw_ger_bund.txt",
                     "common/scripted_triggers/nw_ger_bund.txt", "common/scripted_effects/nw_ger_bund.txt",
                     "common/scripted_effects/nw_ger_compacts.txt", "events/nw_ger_parliament.txt",
                     "events/nw_ger_bund.txt"):
            with self.subTest(path=path):
                script = read(path)
                self.assertNotRegex(script, r"\$(?:PARTNER|COUNTRY|SIDE|LAND|IDEOLOGY)\$")
                self.assertNotRegex(script, r"\bnw[dg]_\w+\s*=\s*\{\s*(?:PARTNER|COUNTRY|SIDE|LAND)\s*=")

    def test_insurgents_cannot_be_appointed(self):
        parliament = parse(read("events/nw_ger_parliament.txt"))

        def nominees(effect):
            values = set()
            for parent in walk(parliament):
                if not isinstance(parent.value, list):
                    continue
                for index, node in enumerate(parent.value):
                    if node.key == effect:
                        self.assertEqual(node.value, "yes")
                        assignment = parent.value[index - 1]
                        self.assertEqual(assignment.key, "set_temp_variable")
                        values.add(val(assignment.value, "nwd_nominee"))
            return values
        opposition = nominees("nwd_struggle")
        self.assertEqual(opposition, {"1", "12", "13", "14", "15", "16"})
        preferences = nominees("nwd_prefer")
        self.assertFalse(preferences & opposition)
        september = parse(read("common/on_actions/nw_ger_september.txt"))
        self.assertIn("1937.09.11", triggers(september, "date"))
        self.assertTrue({"nwd_mutinous", "nwd_challenge"} <= triggers(september, "has_country_flag"))

    def test_union_programmes(self):
        def programmes(name, kind):
            nodes = parse(read(f"common/national_focus/nw_ger_{name}.txt"))
            items = vals(val(nodes, "focus_tree", nodes), kind)
            return {val(f, "id"): f for f in items}
        joint = programmes("bund_joint", "joint_focus")
        self.assertEqual(len(joint), 30)
        for name, count in (("bund", 75), ("land", 42)):
            foci = {**joint, **programmes(name, "focus")}
            self.assertEqual(len(foci), count)
            for key, focus in foci.items():
                for req in vals(focus, "prerequisite"):
                    self.assertLessEqual(set(vals(req, "focus")), set(foci), key)
                for exclusion in vals(focus, "mutually_exclusive"):
                    for other in vals(exclusion, "focus"):
                        self.assertIn(key, triggers(val(foci[other], "mutually_exclusive"), "focus"))
        countries = triggers(parse(read("common/scripted_triggers/nw_ger_bund.txt")), "is_owned_by")
        self.assertIn("ENG", countries)
        self.assertNotIn("FIN", countries)
