"""Static regression checks for the German assembly, ballots and September fronts."""
from collections import Counter
from itertools import product
from operator import eq, gt, lt
from pathlib import Path
import re

from pdx_source import parse, val, vals, walk

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def assignments(nodes, prefix):
    return {entry.key: int(entry.value) for entry in walk(nodes)
            if entry.key and entry.key.startswith(prefix) and str(entry.value).isdigit()}


def ballot(nodes, values, combine=all):
    """Evaluate the boolean subset used for votes and branch visibility."""
    def test(node):
        if node.key == "NOT":
            return not ballot(node.value, values, any)
        if node.key in ("AND", "OR"):
            return ballot(node.value, values, any if node.key == "OR" else all)
        if node.key == "has_country_flag":
            return values[node.value]
        assert node.key == "check_variable" and len(node.value) == 1
        check = node.value[0]
        return {"=": eq, ">": gt, "<": lt}[check.op](values[check.key], int(check.value))
    return combine(test(n) for n in nodes)


def check_seats():
    effects = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
    initial = assignments(val(effects, "nw_ger_init"), "nw_seat_")
    assert set(initial) == {f"nw_seat_{n}" for n in range(1, 398)}
    assert Counter(initial.values()) == {1: 56, 2: 147, 3: 41, 4: 68, 5: 85}
    splits = [assignments(n.value, "nw_seat_") for n in effects if n.key.startswith("nwb_split_")]
    assert len(splits) == 11
    events = vals(parse(read("events/nw_ger_parliament.txt")), "country_event")
    election = next(e for e in events if val(e, "id") == "nwber.27")
    swings = [assignments(opt, "nw_seat_") for opt in vals(election, "option")]
    assert len(swings) == 3 and all(len(sw) == 8 for sw in swings)
    for bits in product((False, True), repeat=len(splits)):
        seats = initial.copy()
        for active, changes in zip(bits, splits):
            if active:
                seats.update(changes)
        for changes in swings:
            actual = seats | changes
            assert len(actual) == 397 and len(set(actual.values())) == 5 + sum(bits)
    emergency = val(parse(read("common/scripted_effects/nw_ger_september.txt")), "nwb_all_lists")
    expected = assignments(emergency, "nw_")
    names = "kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ council peace union nation".split()
    seats.update(assignments(emergency, "nw_seat_"))
    assert Counter(seats.values()) == {i: expected["nw_" + k] for i, k in enumerate(names, 1)}


def check_votes():
    triggers = parse(read("common/scripted_triggers/nw_ger_votes.txt"))
    for yes, prussia, alsace in product(range(59), (False, True), (False, True)):
        if (prussia and yes < 17) or (not prussia and yes > 41):
            continue
        total = yes + 3 * alsace
        expected = yes >= 29 if prussia and alsace else total >= 31
        values = dict(nwb_count=total, nwb_const=yes, nwb_pryes=prussia)
        assert ballot(val(triggers, "nwb_pass"), values) == expected, values
    for votes, veto, bavaria in product((198, 203, 244, 253, 264, 265, 271), range(59), (0, 6)):
        values = dict(nwb_support=votes, nwb_veto=veto, nwb_yes1=bavaria)
        assert ballot(val(triggers, "nwb_reform"), values) == bool(votes >= 265 and veto < 14 and bavaria)


def check_fronts():
    data = read("common/scripted_effects/nw_ger_september.txt")
    assert "transfer_units_fraction" not in data, "Unsafe during initialization of new participants"
    sectors = val(parse(read("common/decisions/nw_ger_september.txt")), "nwb_fronts")
    assert len(sectors) == 31
    for sector in sectors:
        assert val(sector.value, "days_remove") == "30"
        assert val(sector.value, "on_map_mode") == "map_and_decisions_view"
        target = val(val(sector.value, "highlight_states"), "highlight_state_targets")
        assert val(target, "state") == sector.key.split("_")[-1]
    sources = [*ROOT.glob("common/**/nw_ger*.txt"), *ROOT.glob("events/nw_ger*.txt")]
    scripts = "\n".join(read(p) for p in sources)
    calls = set(re.findall(r"country_event\s*=\s*\{\s*id\s*=\s*(nw(?:sept|ber|lands|bills|register|overseas)\.\d+)", scripts))
    definitions = [val(n, "id") for p in ROOT.glob("events/nw_ger*.txt")
                   for n in vals(parse(read(p)), "country_event")]
    assert len(set(definitions)) == len(definitions)
    assert set(definitions) == calls, set(definitions) ^ calls



def german_views(tree):
    """Evaluate the tree's allow_branch guards for each legal set of flags."""
    fs = {val(f, "id"): f for f in vals(tree, "focus")}
    governments = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
    cases = {"start": Counter(nwb_head=2), "budget": Counter(nwb_budget=True),
             "kaiser": Counter(nwb_crown=True, nwb_budget=True)}
    for effect in governments:
        if not effect.key.startswith("nwb_form_"):
            continue
        course = next(e.key for e in effect.value if e.key.startswith("nwb_course_"))
        head = int(val(val(effect.value, "set_variable"), "nwb_head"))
        cases[effect.key[9:]] = Counter({"nwb_budget": True, course.replace("_course", ""): True,
                                         "nwb_head": head})
    regions = {"bvp", "rhein", "city", "polish", "saxony", "wur"}
    for side in "kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ council peace union nation north silesia polish court saxony wur".split():
        cases["front_" + side] = Counter({"nwb_belligerent": True, "nwb_front_" + side: True,
                                           "nwb_regional": side in regions})
    views = {}
    for case, flags in cases.items():
        if case not in ("start", "budget") and not flags["nwb_belligerent"]:
            flags.update({"nwb_intro_done": True, "nwb_settled": True})
        visible = set()
        for key, focus in fs.items():
            if ballot(val(focus, "allow_branch", []), flags):
                visible.add(key)
        # A hidden prerequisite hides descendants. An OR needs one visible parent.
        while True:
            remaining = {k for k in visible if all(visible.intersection(vals(group, "focus"))
                         for group in vals(fs[k], "prerequisite"))}
            if remaining == visible:
                break
            visible = remaining
        if case in ("start", "budget"):
            assert not set(visible).intersection({"NW_GER_world", "NW_GER_vienna", "NW_GER_sea", "NW_GER_vosges", "NW_GER_house"})
        views[case] = sorted(visible)
    assert set.union(*(set(v) for v in views.values())) == set(fs), "Unreachable German focus"
    return views


def check_bills():
    fx = parse(read("common/scripted_effects/nw_ger_bills.txt"))
    division = vals(val(fx, "nwb_division"), "if")
    assert len(division) == 17
    loc = read("localisation/russian/nw_ger_bills_l_russian.yml")
    labels = read("localisation/russian/nw_ger_parliament_l_russian.yml")
    for bill in range(1, 21):
        assert f"nwb_Detail_{bill}:0" in loc and f"nwb_Title_{bill}:0" in loc
        for rule in division[:-1]:
            party = val(rule, "set_country_flag").removeprefix("nwb_yes_")
            assert val(val(rule, "add_to_variable"), "value") == "nw_" + party
            assert "[GetNwbVote" + party + "]" in labels
            for seats, member, whip in product((0, 1), (False, True), ("free", "for", "against")):
                flags = Counter({"nwb_bill": bill, "nw_" + party: seats, "nw_coal_" + party: member,
                                 "nwb_whip_" + whip: True})
                result = ballot(val(rule, "limit"), flags)
                if not seats:
                    assert not result
                elif member and whip != "free":
                    assert result == (whip == "for")
                else:
                    flags["nw_coal_" + party] = False
                    flags["nwb_whip_" + whip] = False
                    assert result == ballot(val(rule, "limit"), flags)
    init = val(parse(read("common/scripted_effects/nw_ger_parliament.txt")), "nw_ger_init")
    assert val(init, "nwb_open_session") == "yes"
    flags = Counter(assignments(init, "nw_"))
    flags.update(vals(init, "set_country_flag"))
    flags["nwb_bill"] = int(val(val(val(fx, "nwb_open_session"), "set_variable"), "nwb_bill"))
    for whip, expected in (("free", 256), ("for", 312), ("against", 109)):
        votes = flags.copy()
        votes["nwb_whip_" + whip] = True
        assert sum(votes[val(val(rule, "add_to_variable"), "value")] for rule in division[:-1]
                   if ballot(val(rule, "limit"), votes)) == expected
    for path in ("common/decisions/categories/nw_ger_bundesrat.txt", "common/scripted_guis/nw_parliament.txt"):
        assert "nwb_commission" not in read(path)


# Political modules share a country prefix with the opening and development focuses.
POLITICAL = tuple(f"NW_GER_{kind}_" for kind in (
    "campaign", "emergency", "front", "land", "muster", "policy", "program", "relief",
))


def check_path_choices(fs, case, visible, position):
    """Count only playable programme nodes, excluding the common constitutional tree."""
    active = {k for k in visible if k.startswith(POLITICAL)}
    if case in {"start", "budget"}:
        assert not active
        return
    civil = case.startswith("front_")
    for key in active:
        gate = val(fs[key], "allow_branch")
        assert gate and val(fs[key], "completion_reward"), key
        assert ("nwb_belligerent" in vals(gate, "has_country_flag")) == civil, key
    pairs = []
    for key in sorted(active):
        for exclusion in vals(fs[key], "mutually_exclusive"):
            for other in vals(exclusion, "focus"):
                assert other in active and any(key in vals(n, "focus")
                    for n in vals(fs[other], "mutually_exclusive")), (case, key, other)
                if key < other:
                    pairs.append((key, other))
    if civil:
        expected = 2 if case in {"front_kpd", "front_council"} else 1
    else:
        expected = 2 if case in {"centre", "nlp", "council"} else 3
    assert len(pairs) == expected, case
    for skipped in product(*pairs):
        done = set()
        for key in sorted(active - set(skipped), key=lambda k: position[k][1]):
            for group in vals(fs[key], "prerequisite"):
                assert done.intersection(vals(group, "focus")), (case, key, skipped)
            done.add(key)
        assert len(done) >= 30, (case, len(done))
        if not civil:
            assert f"NW_GER_policy_{case}_29" in done
        else:
            assert f"NW_GER_campaign_{case[6:]}_8" in done


def check_development(fs, position, views):
    """Both procurement policies and both naval doctrines must reach their finales."""
    loc = read("localisation/russian/nw_focus_ger_l_russian.yml")
    for branch, count, last in (("works", 34, "finish"), ("heer", 30, "command"),
                                ("marine", 26, "finish"), ("luft", 25, "finish")):
        prefix = f"NW_GER_{branch}_"
        keys = {k for k in fs if k.startswith(prefix)}
        assert len(keys) == count
        for case, visible in views.items():
            assert keys.intersection(visible) == (set() if case.startswith("front_") else keys), case
        alternatives = {}
        for k in keys:
            assert f" {k}:0 " in loc and f" {k}_desc:0 " in loc and val(fs[k], "completion_reward"), k
            for other in vals(val(fs[k], "mutually_exclusive", []), "focus"):
                alternatives[k] = other
        assert len(alternatives) == 2 and all(alternatives[v] == k for k, v in alternatives.items())
        for excluded in alternatives:
            done = set()
            for k in sorted(keys - {excluded}, key=lambda k: position[k][1]):
                if all(done.intersection(vals(gr, "focus")) for gr in vals(fs[k], "prerequisite")):
                    done.add(k)
            # Selecting a fleet doctrine also excludes the other doctrine's training course.
            assert len(done) == count - (2 if branch == "marine" else 1), keys - done
            assert prefix + last in done, excluded


def check_programmes():
    tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
    fs = {val(f, "id"): f for f in vals(tree, "focus")}
    loc = read("localisation/russian/nw_ger_mandates_l_russian.yml") + read("localisation/russian/nw_ger_programmes_l_russian.yml") + read("localisation/russian/nw_ger_kingdoms_l_russian.yml")
    position = {}

    def coordinates(k):
        if k not in position:
            focus = fs[k]
            parent = val(focus, "relative_position_id")
            origin = coordinates(parent) if parent else (0, 0)
            offsets = vals(focus, "offset")
            assert len(offsets) <= 1, k
            position[k] = tuple(base + int(val(focus, axis)) + sum(int(val(o, axis)) for o in offsets)
                                for base, axis in zip(origin, ("x", "y")))
        return position[k]

    for key in fs:
        coordinates(key)
        if key.startswith(POLITICAL):
            assert f" {key}:0 " in loc and f" {key}_desc:0 " in loc
    governments = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
    debug = read("common/decisions/nw_ger_debug.txt")
    normal = [k for k in fs if not k.startswith(POLITICAL) and
              not re.fullmatch(r"NW_GER_(crown|emergency|house|republic|labour|soviet|union|nation)\d?", k)]
    def check_layout(visible):
        cells = sorted((position[k][1], position[k][0], k) for k in visible)
        for (y, x, a), (v, u, b) in zip(cells, cells[1:]):
            assert v != y or u - x >= 2, (a, b, x, u, y)

    views = german_views(tree)
    check_development(fs, position, views)
    layouts = set()
    for case, visible in views.items():
        check_layout(visible)
        check_path_choices(fs, case, visible, position)
        if case not in {"start", "budget"} and not case.startswith("front_"):
            layout = frozenset(position[k] for k in visible if k.startswith(POLITICAL))
            assert len(layout) == 33 and layout not in layouts, case
            layouts.add(layout)
        occupied = {position[k] for k in visible}
        for key in visible:
            assert not vals(fs[key], "offset"), key
            for group in vals(fs[key], "prerequisite"):
                for parent in vals(group, "focus"):
                    if parent in visible:
                        assert position[parent][1] < position[key][1], (case, key, parent)
                        if key.startswith("NW_GER_policy_"):
                            for y in range(position[parent][1] + 1, position[key][1]):
                                for x in (position[parent][0], position[key][0]):
                                    assert (x, y) not in occupied, (case, key, parent, x, y)
    check_layout(normal)
    for effect in governments:
        if not effect.key.startswith("nwb_form_"):
            continue
        party = effect.key.removeprefix("nwb_form_")
        course = next(e.key.removeprefix("nwb_course_") for e in effect.value if e.key.startswith("nwb_course_"))
        assert f"nwb_test_{party} =" in debug
        active = [k for k in fs if k.startswith(f"NW_GER_program_{party}_") or re.fullmatch(rf"NW_GER_{course}\d?", k)]
        assert len(active) == 12, party
        check_layout(normal + active)
    regions = {"bvp", "rhein", "city", "polish", "saxony", "wur"}
    for side in "kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ council peace union nation north silesia polish court saxony wur".split():
        active = [k for k in fs if k.startswith(f"NW_GER_front_{side}_")]
        assert len(active) == 4, side
        check_layout(active + ([f"NW_GER_land_{i}" for i in range(4)] if side in regions else []))
    assert "nwb_land0" not in read("common/scripted_effects/nw_ger_september.txt")
    for i in range(1, 4):
        assert f"nwb_test_corps{i} =" in debug
        assert f"nwb_test_land{i} =" in debug
        assert f"nwb_prepare_land_{i} = yes" in read("common/scripted_effects/nw_ger_kingdoms.txt")
        corps = parse(read(f"history/units/nw_ger_corps_{i}.txt"))
        assert len(vals(val(corps, "units"), "division")) == 1
        assert f"nwb_corps_mobilise_{i} = yes" in read("events/nw_ger_kingdoms.txt")
        assert f"nwb_raise_wave_{i}_yes = yes" in read("common/decisions/nw_ger_communes.txt")
    muster = read("common/scripted_effects/nw_ger_consciousness.txt")
    assert "$" not in muster
    for i in range(1, 4):
        assert f"load_oob = nw_ger_corps_{i}" in muster
        assert f"nwb_raise_wave_{i}_no = yes" in muster
    assert muster.count("every_owned_state =") == 1
    assert "id = nwlands.10 days = 1" in read("common/scripted_effects/nw_ger_kingdoms.txt")
    assert "transfer_units_fraction" not in read("common/scripted_effects/nw_ger_kingdoms.txt")
    assert re.findall(r"army_ratio = (0[.]\d+)", muster) == [f"{i/100:.2f}" for i in range(25, 0, -1)]
    gui = read("interface/nw_ger_parliament.gui")
    actions = read("common/scripted_guis/nw_parliament.txt")
    for row in re.findall(r'buttonType = \{ name = "((?:landpick|pick)\w+)"', gui):
        assert row + "_click =" in actions and row + "_visible =" in actions
    assert gui.count('name = "insignia') == 14


if __name__ == "__main__":
    check_seats()
    check_votes()
    check_fronts()
    check_bills()
    check_programmes()
    print("German assembly, 6144 seat configurations, ballots, event links, front sectors and focus branches OK")
