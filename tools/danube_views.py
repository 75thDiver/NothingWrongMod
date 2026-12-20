"""Layouts actually visible after Vienna's two successive votes."""
from pdx_source import val, vals, walk


def austrian_views(tree, positions):
    focuses = {val(f, "id"): f for f in vals(tree, "focus")}
    for route in ("opening", "equal", "popular", "bohemia", "governors", "staff"):
        live = {"nws_vienna", "nws_answers"}
        if route != "opening":
            live.update(("nws_austria", "nw_council_aus_backs_" + route,
                         "nws_directive" if route in ("governors", "staff") else "nws_compact"))
        visible = {}
        for key, focus in focuses.items():
            guard = val(focus, "allow_branch", [])
            flags = {n.value for n in walk(guard) if n.key == "has_country_flag"}
            if not flags or flags & live:
                x, y = positions[key]
                if key.startswith("NW_AUS_council_after_"):
                    heir_y = positions["NW_AUS_council_after_heir"][1]
                    y += positions[f"NW_AUS_council_{route}_charter"][1] + 1 - heir_y
                visible[key] = (x, y)
        yield route, visible
