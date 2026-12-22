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
    calls = set(re.findall(r"country_event\s*=\s*\{\s*id\s*=\s*(nw(?:sept|ber|lands|bills|register|bound|repair|overseas|compact|int|rva)\.\d+)", scripts))
    definitions = [val(n, "id") for p in ROOT.glob("events/nw_ger*.txt")
                   for n in vals(parse(read(p)), "country_event")]
    assert len(set(definitions)) == len(definitions)
    assert set(definitions) == calls, set(definitions) ^ calls



def german_views(tree, *, postwar=False):
    """Evaluate the tree's allow_branch guards for each legal set of flags."""
    fs = {val(f, "id"): f for f in vals(tree, "focus")}
    governments = parse(read("common/scripted_effects/nw_ger_parliament.txt"))
    cases = {"start": Counter(nwb_head=2), "budget": Counter(nwb_budget=True),
             "kaiser": Counter(nwb_crown=True, nwb_budget=True),
             "staff": Counter(nwb_crown=True, nwb_budget=True, nwd_staff=True)}
    for effect in governments:
        if not effect.key.startswith("nwb_form_"):
            continue
        course = next(e.key for e in effect.value if e.key.startswith("nwb_course_"))
        head = int(val(val(effect.value, "set_variable"), "nwb_head"))
        cases[effect.key[9:]] = Counter({"nwb_budget": True, course.replace("_course", ""): True,
                                         "nwb_head": head})
    cases["uspd"] = cases["spd"].copy()
    cases["uspd"]["nwg_independents"] = True
    regions = {"bvp", "rhein", "city", "polish", "silesia", "saxony", "wur"}
    for side in "kpd spd fvp centre dnvp bvp rhein farm westarp nlp city christ council peace union nation north silesia polish court saxony wur".split():
        cases["front_" + side] = Counter({"nwb_belligerent": True, "nwb_front_" + side: True,
                                           "nwb_regional": side in regions})
    views = {}
    for case, flags in cases.items():
        if case not in ("start", "budget") and not flags["nwb_belligerent"]:
            flags.update({"nwb_intro_done": True, "nwb_settled": True})
            if postwar:
                flags["nwa_victory"] = True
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
        views[case] = sorted(visible)
    # A signed order, a reading and even a budget cannot appoint a government.
    for case in ("start", "budget"):
        assert not views[case], (case, views[case])
    for case, flags in cases.items():
        if case in ("start", "budget") or case.startswith("front_"):
            continue
        parties = {k.split("_")[3] for k in views[case]
                   if k.startswith("NW_DE_p_")}
        assert parties == {case}, (case, parties)
        premature = flags.copy()
        premature["nwb_settled"] = False
        for key in views[case]:
            assert not ballot(val(fs[key], "allow_branch"), premature), (case, key)
    reached = set.union(*(set(v) for v in views.values()))
    recovery = {k for k in fs if k.startswith("NW_DE_restore_")}
    assert reached == (set(fs) if postwar else set(fs) - recovery), "Unreachable German focus"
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


def check_routes(fs, keys, goal, minimum, *, political=False):
    """Trace choices including multi-focus detours, rejecting stranded branches."""
    keys = set(keys)
    rows = {k: int(val(fs[k], "y")) for k in keys}
    dependencies = {k: [set(vals(g, "focus")) for g in vals(fs[k], "prerequisite")] for k in keys}
    choices = {k: set(vals(val(fs[k], "mutually_exclusive", []), "focus")) for k in keys}
    for key in keys:
        assert len(choices[key]) <= 1
        for other in choices[key]:
            assert choices[other] == {key}
        for group in dependencies[key]:
            assert group and group <= keys and all(rows[a] < rows[key] for a in group), key
    pairs = [(k, other) for k in keys for other in choices[k] if k < other]
    if political:
        roots = [k for k in keys if not dependencies[k]]
        assert len(roots) == 1 and roots[0].endswith("_mandate"), roots
        assert pairs, goal
        # The final settlement must descend from all the policy and foreign affairs arms.
        visited = {goal}
        for k in sorted(keys, key=rows.get, reverse=True):
            if k in visited:
                visited.update(*dependencies[k])
        optional = {"NW_DE_p_uspd_moscow", "NW_DE_p_uspd_cargo"} if goal == "NW_DE_p_uspd_settlement" else set()
        assert keys - visited == optional, keys - visited
    reachable = set()
    for skipped in product(*pairs):
        done = set()
        for k in sorted(keys - set(skipped), key=rows.get):
            # Descendants of an excluded policy can stay closed up to an OR junction.
            if all(group & done for group in dependencies[k]):
                done.add(k)
        assert goal in done and len(done) >= minimum, (goal, len(done), skipped)
        blocked = keys - set(skipped) - done
        # All other programmes have immediate junctions and must remain fully playable.
        if goal == "NW_DE_p_kaiser_settlement":
            # Recognition and conquest reunite at the coast. The governors' choice
            # belongs only to conquest, so its unskipped arm can also be inaccessible.
            prefix = "NW_DE_p_kaiser_"
            lane = ({"claimants", "subdue", "bargain", "customhouses", "protectorate"}
                    if prefix + "conquest" in skipped else {"rally"})
            assert blocked == {prefix + suffix for suffix in lane} - set(skipped), (skipped, blocked)
        else:
            assert not blocked, (skipped, blocked)
        reachable.update(done)
    assert reachable == keys, ("unreachable", keys - reachable)


def check_programmes():
    tree = val(parse(read("common/national_focus/nw_ger.txt")), "focus_tree")
    fs = {val(f, "id"): f for f in vals(tree, "focus")}
    loc = set()
    for file in ("focus_ger", "ger_mandates", "ger_programmes", "ger_recovery", "ger_crown", "ger_interregnum"):
        loc.update(re.findall(r"^ (NW_DE_\w+):0 ", read(f"localisation/russian/nw_{file}_l_russian.yml"), re.M))
    for k, f in fs.items():
        assert k.startswith("NW_DE_") and {k, k + "_desc"} <= loc, k
        assert val(f, "completion_reward") and val(f, "allow_branch"), k
        assert val(val(val(f, "available"), "hidden_trigger"), "nwp_play_ger") == "yes", k
    views = german_views(tree)
    recovery = {k for k in fs if k.startswith("NW_DE_restore_")}
    layouts = set()
    for case, visible in german_views(tree, postwar=True).items():
        cells = sorted((int(val(fs[k], "y")), int(val(fs[k], "x")), k) for k in visible)
        for (y, x, a), (v, u, b) in zip(cells, cells[1:]):
            assert v != y or u - x >= 2, (case, a, b, x, u, y)
        if case in {"start", "budget"}:
            continue
        if case.startswith("front_"):
            side = case[6:]
            assert set(visible) == set(views[case])
            assert all(k.startswith(("NW_DE_war_" + side + "_", "NW_DE_war_county_",
                                     "NW_DE_war_arms_", "NW_DE_war_aid_")) for k in visible)
            assert ("NW_DE_war_county_0" in visible) == (side in {"bvp", "rhein", "city", "polish", "silesia", "saxony", "wur"})
            assert sum("_dispatch" in k for k in visible) == (2 if side in {"kpd", "council"} else 0)
            check_routes(fs, visible, f"NW_DE_war_{side}_end", 30)
            continue
        assert set(visible) - set(views[case]) == recovery, case
        policy = {k for k in visible if k.startswith("NW_DE_p_")}
        check_routes(fs, policy, f"NW_DE_p_{case}_settlement", 40, political=True)
        layout = frozenset((y, x) for y, x, k in cells if k in policy)
        assert layout not in layouts, case
        layouts.add(layout)
        plans = set(views[case]) - policy
        assert all(not k.startswith("NW_DE_war_") for k in plans)
        if case in {"kaiser", "westarp", "staff", "dnvp", "union", "farm", "nlp", "fvp", "centre"}:
            budget = "NW_DE_imperial_budget"
            arms = ({"ord", "free"} if case in {"kaiser", "westarp"} else
                    {"ord"} if case in {"staff", "dnvp", "union"} else {"free"})
            accounted = {budget}
            for arm in arms:
                prefix = "NW_DE_" + arm + "_"
                branch = {k for k in plans if k.startswith(prefix)}
                accounted.update(branch)
                entry = prefix + "course"
                other = "NW_DE_free_course" if arm == "ord" else "NW_DE_ord_course"
                assert vals(val(fs[entry], "mutually_exclusive"), "focus") == [other]
                assert vals(val(fs[entry], "prerequisite"), "focus") == [budget]
                for sector, minimum in (("army", 20), ("industry", 22), ("sea", 16), ("sky", 16)):
                    assert sum(k.startswith(prefix + sector + "_") for k in branch) >= minimum
                # Check both possible commitments independently, including fixed cabinets.
                selected = dict(fs)
                selected[entry] = [n for n in fs[entry] if n.key != "mutually_exclusive"]
                check_routes(selected, branch | {budget}, prefix + "end", 81)
                ancestors = {prefix + "end"}
                for k in sorted(branch, key=lambda x: int(val(fs[x], "y")), reverse=True):
                    if k in ancestors:
                        for group in vals(fs[k], "prerequisite"):
                            ancestors.update(vals(group, "focus"))
                assert ancestors == branch | {budget}, (case, branch - ancestors)
            assert plans == accounted, (case, plans ^ accounted)
            continue
        for sector, minimum in (("army", 20), ("industry", 22), ("sea", 16), ("sky", 16)):
            programme = {k for k in plans if k.startswith("NW_DE_" + sector + "_")}
            end, = (k for k in programme if k.endswith("_end"))
            check_routes(fs, programme, end, minimum)
        credit, = (k for k in plans if k.startswith("NW_DE_credit_") and k.endswith("_end"))
        check_routes(fs, plans, credit, 80)
    assert len(layouts) == 16
    debug = read("common/decisions/nw_ger_debug.txt")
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
