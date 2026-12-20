"""Reachability of the national political programmes, independent of the economic trees.

Run with python tools/test_cabinet_paths.py. Conditions external to the new
branch (election, winning side, previous cabinet) are assumed satisfied.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import unittest

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return parse((ROOT / path).read_text(encoding="utf-8-sig"))


def options(file):
    return {val(e, "id"): vals(e, "option")
            for e in vals(read("events/" + file + ".txt"), "country_event")}


def flags(nodes, kind):
    return {item.value for item in walk(nodes)
            if item.key == kind and isinstance(item.value, str)}


def paths():
    for path in sorted((ROOT / "common/national_focus").glob("nw_*.txt")):
        if "_council_agenda" not in path.read_text(encoding="utf-8-sig"):
            continue
        tree = val(read(path), "focus_tree")
        f = {val(a, "id"): a for a in vals(tree, "focus")}
        yield val(tree, "id"), f


def routes(f):
    """Expand OR groups one option at a time. Count a shared ancestor only once."""
    excluded = {k: flags(val(v, "mutually_exclusive", []), "focus") for k, v in f.items()}

    @lru_cache(None)
    def visit(k):
        choices = [
            [route for parent in vals(group, "focus") for route in visit(parent)]
            for group in vals(f[k], "prerequisite")
        ]
        variants = set()
        for parts in product(*choices):
            route = frozenset([k]).union(*parts)
            if not any(excluded[n] & route for n in route):
                variants.add(route)
        return variants

    for k in f:
        if "_council_" not in k or not k.endswith("_settlement"):
            continue
        stem = k.removesuffix("_settlement")
        end = stem + "_charter"
        mandate = stem.replace("_council_", "_council_mandate_")
        yield k, end, mandate, visit(end)


def endings(f, charter):
    """All compatible continuations once this cabinet has enacted its charter."""
    after = {k: v for k, v in f.items() if "_council_after_" in k}
    requirements = {k: [set(vals(g, "focus")) for g in vals(v, "prerequisite")]
                    for k, v in after.items()}
    excluded = {k: flags(val(v, "mutually_exclusive", []), "focus")
                for k, v in after.items()}

    @lru_cache(None)
    def expand(chosen):
        ready = {k for k in after if k not in chosen and not excluded[k] & chosen
                 and all(group & chosen for group in requirements[k])}
        if not ready:
            return {chosen - {charter}}
        required = {k for k in ready if not excluded[k]}
        if required:
            return expand(chosen | required)
        return set.union(*(expand(chosen | {k}) for k in ready))

    return expand(frozenset({charter}))


class PoliticalProgrammes(unittest.TestCase):
    def test_localisation(self):
        strings = {}
        for file in ("nw_cabinet", "nw_session", "nw_fleet", "nw_focus_aus", "nw_polish_union",
                     "nw_course", "nw_harbours"):
            source = ROOT / f"localisation/russian/{file}_l_russian.yml"
            self.assertTrue(source.read_bytes().startswith(b"\xef\xbb\xbf"))
            for line in source.read_text(encoding="utf-8-sig").splitlines()[1:]:
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                key, text = line.strip().split(":0 ", 1)
                self.assertNotIn(key, strings)
                strings[key] = text.strip('"')
        for tree, f in paths():
            titles = set()
            agenda, = (k for k in f if k.endswith("_council_agenda"))
            for key, focus in f.items():
                if key != agenda and val(focus, "relative_position_id") != agenda:
                    continue
                title = strings[key]
                self.assertTrue(title and strings[key + "_desc"])
                self.assertNotIn(title, titles, (tree, title))
                titles.add(title)
            for start, _, _, _ in routes(f):
                stem = start.removesuffix("_settlement")
                descriptions = {strings[stem + suffix + "_desc"]
                                for suffix in ("_agreement", "_order", "_dispute")}
                self.assertEqual(len(descriptions), 3)

    def test_endings(self):
        talks = options("nw_conferences")
        used = set()
        for tree, f in paths():
            after = {k for k in f if "_council_after_" in k}
            nonterminal = {p for k in after for g in vals(f[k], "prerequisite")
                           for p in vals(g, "focus")}
            reached = set()
            for _, charter, _, _ in routes(f):
                for chain in endings(f, charter):
                    with self.subTest(tree=tree, charter=charter):
                        self.assertTrue(chain - nonterminal)
                        reached.update(chain)
            self.assertEqual(after, reached)
            for key in after:
                self.assertTrue(vals(f[key], "prerequisite"))
                for n in walk(val(f[key], "completion_reward")):
                    if n.key != "country_event":
                        continue
                    event = val(n.value, "id")
                    if key == "NW_AUS_council_after_heir":
                        self.assertEqual(event, "nw_congress.59")
                        self.assertEqual(len(options("nw_congress")[event]), 2)
                        continue
                    if key == "NW_AUS_council_after_seal":
                        self.assertEqual(event, "nw_danube.2")
                        self.assertEqual(len(options("nw_danube")[event]), 3)
                        continue
                    self.assertNotIn(event, used)
                    used.add(event)
                    self.assertEqual(len(talks[event]), 2)
                    replies = [val(t.value, "id") for o in talks[event]
                               for t in walk(o) if t.key == "country_event"]
                    self.assertEqual(len(set(replies)), 2)
                    for r in replies:
                        self.assertEqual(len(talks[r]), 1)
                        used.add(r)
        self.assertEqual(used, set(talks))

    def test_programmes(self):
        coalitions = options("nw_coalitions")
        crises = options("nw_ministries")
        total = count = examined = 0
        for tree, f in paths():
            total += 1
            for settlement, end, mandate, variants in routes(f):
                with self.subTest(tree=tree, programme=end):
                    count += 1
                    self.assertTrue(variants)
                    stem = settlement.removesuffix("_settlement")
                    dispute = stem + "_dispute"
                    reply = {stem + "_agreement", stem + "_order"}
                    self.assertEqual(set.union(*(set(v) & reply for v in variants)), reply)
                    event = val(val(val(f[dispute], "completion_reward"), "country_event"), "id")
                    self.assertEqual(len(crises[event]), 2)
                    supported = [flags(o, "set_country_flag") for o in crises[event]]
                    self.assertEqual(len(set.union(*supported)), 2)
                    for option in reply:
                        required = flags(val(f[option], "available"), "has_country_flag")
                        self.assertEqual(len(required), 1)
                        self.assertIn(required, supported)
                    sitting = val(val(f[mandate], "prerequisite"), "focus")
                    call = val(f[sitting], "completion_reward")
                    if sitting == "NW_ITA_council_sitting_councils":
                        self.assertEqual(flags(val(val(call, "if"), "limit"), "has_completed_focus"),
                                         {"NW_SRI_nenni"})
                        nenni = val(val(val(call, "if"), "country_event"), "id")
                        gramsci = val(val(val(call, "else"), "country_event"), "id")
                        self.assertEqual((nenni, gramsci), ("nwcourse.45", "nw_coalition.42"))
                        ballots = [options("nw_course")[nenni], coalitions[gramsci]]
                    else:
                        initial = val(val(call, "country_event"), "id")
                        ballots = [coalitions[initial]]
                    condition = val(f[mandate], "available")
                    flags_needed = flags(condition, "has_country_flag")
                    if flags_needed:
                        for ballot in ballots:
                            self.assertTrue(any(flags_needed <= flags(o, "set_country_flag")
                                                for o in ballot))
                    else:
                        self.assertEqual(tree, "NW_MAN_commission_tree")
                        self.assertIn(val(condition, "has_completed_focus"), {"NW_MAN_pu", "NW_MAN_red"})
                    for v in variants:
                        examined += 1
                        self.assertTrue({mandate, settlement, dispute, end} <= v)
                        self.assertEqual(len(v & reply), 1)
                        self.assertEqual([n for n in v if "_council_mandate_" in n], [mandate])
                        # Only titles specific to this route. Drop common opening and epilogue.
                        own = {n for n in v if n.startswith(stem + "_")} | {mandate}
                        self.assertGreaterEqual(len(own), 40)
                        for n in own:
                            self.assertIn("FOCUS_FILTER_POLITICAL",
                                          [item.value for item in val(f[n], "search_filters")])
                            self.assertTrue(val(f[n], "completion_reward"))
                        self.assertEqual(len([n for n in own if n.endswith("_act")]), 6)
        self.assertEqual((total, count), (20, 91))
        self.assertGreaterEqual(examined, 2 * count)
        print(f"{total} trees, {count} programmes, {examined} legal combinations")

    def test_event_openings(self):
        session = options("nw_session")
        coalition = options("nw_coalitions")
        turns = {
            "AUS": ("four_crowns", "federal_choice", 3, "renewed_compact", "vienna_directive"),
            "SER": ("budget", "trust", 6, "house", "province"),
            "LBV": ("session", "minutes", 7, "deputies", "office"),
        }
        for tree, f in paths():
            tag = tree.split("_")[1]
            if tag not in turns:
                continue
            root, pivot, number, a, b = turns[tag]
            prefix = f"NW_{tag}_"
            event = f"nw_session.{number}"
            self.assertFalse(val(f[prefix + root], "allow_branch"))
            self.assertIn(event, flags(val(f[prefix + pivot], "completion_reward"), "id"))
            council = {k for k in f if k.startswith(prefix + "council_")}
            guards = {k: flags(val(f[k], "allow_branch", []), "has_country_flag")
                      for k in council | {prefix + a, prefix + b}}
            self.assertTrue(all(guards.values()), tag)
            for i, option in enumerate(session[event]):
                with self.subTest(tag=tag, answer=i):
                    opened = flags(option, "set_country_flag")
                    self.assertIn("yes", flags(option, "mark_focus_tree_layout_dirty"))
                    self.assertTrue(guards[prefix + (a, b)[i]] & opened)
                    self.assertFalse(guards[prefix + (b, a)[i]] & opened)
                    if tag == "AUS":
                        self.assertIn("nws_vienna", guards[prefix + "council_agenda"])
                    else:
                        self.assertTrue(guards[prefix + "council_agenda"] & opened)
                    seat, = [k for k in council if "_sitting_" in k and guards[k] & opened]
                    vote = val(val(val(f[seat], "completion_reward"), "country_event"), "id")
                    for answer in coalition[vote]:
                        self.assertIn("yes", flags(answer, "mark_focus_tree_layout_dirty"))
                        result = flags(answer, "set_country_flag")
                        mandate, = [k for k in council if "_mandate_" in k and guards[k] & result]
                        stem = mandate.replace("_mandate_", "_")
                        self.assertTrue(guards[stem + "_charter"] & result)
                        self.assertEqual({k for k in council if k.endswith("_settlement")
                                          and guards[k] & result}, {stem + "_settlement"})

if __name__ == "__main__":
    unittest.main()
