"""Only combine trees and shared branches which can be visible together."""
from functools import lru_cache
from pathlib import Path
import unittest

from danube_views import austrian_views
from pdx_source import parse, val, vals, walk
from validate_ger_parliament import german_views

FOCUSES = Path(__file__).resolve().parents[1] / "common" / "national_focus"


@lru_cache(None)
def source(name):
    return parse((FOCUSES / f"nw_{name}.txt").read_text(encoding="utf-8-sig"))


def shared(name, prefix=""):
    return {val(n.value, "id"): n.value for n in source(name)
            if n.key in ("shared_focus", "joint_focus") and val(n.value, "id").startswith(prefix)}


def coordinates(foci, tree_id):
    @lru_cache(None)
    def xy(key):
        f = foci[key]
        parent = val(f, "relative_position_id")
        x, y = xy(parent) if parent else (0, 0)
        for shift in vals(f, "offset"):
            if val(val(shift, "trigger"), "has_focus_tree") == tree_id:
                x += int(val(shift, "x", 0))
                y += int(val(shift, "y", 0))
        return x + int(val(f, "x")), y + int(val(f, "y"))
    return {k: xy(k) for k in foci}


def restricted(foci):
    hidden = {k for k, item in foci.items()
              if val(val(item, "allow_branch", []), "nw_danube_restricted") == "no"}
    while True:
        old = len(hidden)
        hidden.update(k for k, f in foci.items()
                      if any(set(vals(g, "focus")) <= hidden for g in vals(f, "prerequisite")))
        if len(hidden) == old:
            return {k: f for k, f in foci.items() if k not in hidden}


def layouts():
    for path in sorted(FOCUSES.glob("nw_*.txt")):
        name = path.stem[3:]
        if name == "sov":
            continue
        tree = val(source(name), "focus_tree")
        if not tree:
            continue
        tag = val(tree, "id")
        f = {val(q, "id"): q for q in vals(tree, "focus")}
        roots = set(vals(tree, "shared_focus"))
        modules = {}
        for key, file in (("NW_DE_joint_open", "ger_bund_joint"), ("NW_DA_pact", "danube"),
                          ("NW_RPK_office", "reichspakt_joint"),
                          ("NW_TUR_credit", "anatolian_programmes"), ("NW_POL_mills", "pol_programmes")):
            if key in roots:
                modules.update(shared(file))
        if name in ("pol_free", "fin_free") and "NW_NR_cooperation" in roots:
            modules.update(shared("new_russia_joint"))
        if name == "generic_development":
            for land in ("HUN", "CRO", "GAL"):
                local = shared("hun" if land == "HUN" else "crown_diets", f"NW_{land}_")
                active = restricted(f) | local | modules
                yield land, active, coordinates(active, tag)
            continue
        all_foci = f | modules
        points = coordinates(all_foci, tag)
        if name == "aus":
            for case, visible in austrian_views(tree, points):
                yield tag + "/" + case, all_foci, visible | {k: points[k] for k in modules}
        elif name == "ger":
            for case, visible in german_views(tree, postwar=True).items():
                yield tag + "/" + case, all_foci, {k: points[k] for k in visible} | {
                    k: points[k] for k in modules if k.startswith("NW_RPK_")}
        else:
            yield tag, all_foci, points


class PoliticalLayout(unittest.TestCase):
    def test_positions(self):
        for case, foci, points in layouts():
            with self.subTest(view=case):
                occupied = {}
                for k, (x, y) in points.items():
                    self.assertGreaterEqual(x, 0, k)
                    self.assertGreaterEqual(y, 0, k)
                    for i in range(x - 1, x + 2):
                        self.assertNotIn((i, y), occupied, (k, occupied.get((i, y))))
                    occupied[x, y] = k
                for k, (x, y) in points.items():
                    for group in vals(foci[k], "prerequisite"):
                        for parent in vals(group, "focus"):
                            if parent not in points:
                                continue
                            row = points[parent][1]
                            self.assertLess(row, y, (parent, k))
                            for b in range(row + 1, y):
                                self.assertNotIn((x, b), occupied, (parent, k, occupied.get((x, b))))


if __name__ == "__main__":
    unittest.main()
