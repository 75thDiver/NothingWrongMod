"""Coexisting political, common and joint branches, with the epilogue offset."""
from pdx_source import val, vals, walk
from hoi4_checks import scenario_views


def polish_views(tid, tree, focuses, actual, positions):
    free = tid == "NW_POL_free_tree"
    code = "pol_free" if free else "pol"
    routes = (("union", "diet", "regent", "marshal") if free else
              ("national", "loyal", "village", "cities"))
    gates = ("sejm", "army_rule") if free else ("crown", "local")
    political = {val(f, "id"): f for f in vals(tree, "focus")}
    development = set(vals(tree, "shared_focus")) - {"NW_NR_cooperation"}
    while True:
        extra = {k for k, f in focuses.items() if val(f, "relative_position_id") in development}
        if extra <= development:
            break
        development.update(extra)
    joint = {k: focuses[k] for k in actual} if free else {}
    for case, layout in scenario_views(tid, tree, joint, positions):
        if not free and case == "civil_war":
            continue
        for index, name in enumerate(routes):
            live = {"nwpl_" + gates[index // 2], f"nw_council_{code}_backs_{name}"}
            result = {k: positions[k] for k in development}
            shift = 0
            for key, pt in layout.items():
                focus = political.get(key, [])
                flags = {n.value for n in walk(val(focus, "allow_branch", []))
                         if n.key == "has_country_flag"}
                if any(k.startswith(("nw_council_", "nwpl_army_rule", "nwpl_sejm",
                                     "nwpl_local", "nwpl_crown")) for k in flags) and not flags & live:
                    continue
                if "_council_after_" in key:
                    for offset in vals(focus, "offset"):
                        if val(val(offset, "trigger"), "has_country_flag") in live:
                            shift = int(val(offset, "y"))
                    pt = pt[0], pt[1] + shift
                result[key] = pt
            yield case + "/" + name, result
