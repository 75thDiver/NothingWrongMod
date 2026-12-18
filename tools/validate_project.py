"""Portable, read-only source checks. Does not emulate or launch HOI4."""

from pathlib import Path
import json
import re

from pdx_source import atom, parse, val, vals, walk


MOD = Path(__file__).resolve().parents[1]
checks = []
warnings = []


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def load(path):
    return parse(path.read_text(encoding="utf-8-sig"))


# Only direct children of an ideology group's types block register as subtypes.
subtypes = {}
for path in sorted((MOD / "common/ideologies").glob("*.txt")):
    for ideologies in vals(load(path), "ideologies"):
        for group in ideologies:
            for types in vals(group.value, "types"):
                for subtype in types:
                    check(f"{path.name}: unique ideology subtype {subtype.key}",
                          subtype.key is not None and subtype.key not in subtypes)
                    subtypes[subtype.key] = group.key
                check(f"{path.name}: custom subtypes are direct children of {group.key}.types",
                      all(not node.key or not node.key.startswith("nw_")
                          for subtype in types for node in walk(subtype.value)))

custom_subtype_ref = re.compile(r'\b(?:ideology|has_country_leader_ideology)\s*=\s*"?(nw_\w+)')
for folder in ("common", "events", "history"):
    for path in sorted((MOD / folder).rglob("*.txt")):
        source = path.read_text(encoding="utf-8-sig", errors="replace")
        for subtype in set(custom_subtype_ref.findall(re.sub(r"(?m)#.*$", "", source))):
            check(f"{path.relative_to(MOD)}: registered ideology subtype {subtype}",
                  subtype in subtypes)


# Engine only registers hooks within the on_actions container.
for path in sorted((MOD / "common/on_actions").glob("*.txt")):
    nodes = load(path)
    check(str(path.relative_to(MOD)) + ": on_actions root container",
          all(node.key == "on_actions" and isinstance(node.value, list)
              for node in nodes))

focuses = {}
trees = {}
for path in sorted((MOD / "common/national_focus").glob("*.txt")):
    for tree in vals(load(path), "focus_tree"):
        tree_id = atom(val(tree, "id"))
        check("unique tree " + tree_id, tree_id not in trees)
        trees[tree_id] = tree
        for focus in vals(tree, "focus"):
            focus_id = atom(val(focus, "id"))
            check("unique focus " + focus_id, focus_id not in focuses)
            focuses[focus_id] = focus

for focus_id, focus in focuses.items():
    for prerequisite in vals(focus, "prerequisite"):
        references = [atom(item) for item in vals(prerequisite, "focus")]
        check(focus_id + ": prerequisites exist", all(reference in focuses for reference in references))
        if len(references) > 1:
            warnings.append(
                {"focus": focus_id, "kind": "OR prerequisite, review only", "members": references}
            )
    for reference in vals(focus, "relative_position_id"):
        check(focus_id + ": relative parent exists", atom(reference) in focuses)

positions = {}
pending = set()


def position(focus_id):
    if focus_id in positions:
        return positions[focus_id]
    check(focus_id + ": no relative-position cycle", focus_id not in pending)
    pending.add(focus_id)
    focus = focuses[focus_id]
    x = float(val(focus, "x", "0"))
    y = float(val(focus, "y", "0"))
    parent = atom(val(focus, "relative_position_id"))
    if parent:
        parent_x, parent_y = position(parent)
        x += parent_x
        y += parent_y
    positions[focus_id] = (x, y)
    pending.remove(focus_id)
    return x, y


for focus_id in focuses:
    position(focus_id)

for tree_id, tree in trees.items():
    if tree_id == "NW14_GER_tree":
        from validate_ger_parliament import german_views
        layouts = german_views(tree).values()
    else:
        layouts = [[atom(val(f, "id")) for f in vals(tree, "focus")]]
    reported = set()
    for layout in layouts:
        occupied = {}
        for focus_id in layout:
            coordinates = positions[focus_id]
            other = occupied.get(coordinates)
            if other and (other, focus_id) not in reported:
                reported.add((other, focus_id))
                warnings.append({"tree": tree_id, "kind": "same resolved position",
                                 "focuses": [other, focus_id], "position": coordinates})
            occupied[coordinates] = focus_id


check("generic_focus restored", "generic_focus" in trees and "liberty_ethos" in focuses)
check(
    "only NW generic is default",
    [tree_id for tree_id, tree in trees.items() if val(tree, "default") == "yes"]
    == ["NW_generic_development"],
)

protected = {
    "NW14_SOV_succession_memorandum": "NW14_SOV_medical_council",
    "NW14_SOV_russian_crossroads": "NW14_SOV_succession_memorandum",
    "NW14_SOV_mobilisation_depots": "NW14_SOV_eastern_audit",
}
protected.update(
    {
        "NW14_SOV_" + branch + "_long_final": "NW14_SOV_" + branch + "_long_17"
        for branch in ("kirill", "black")
    }
)
# The owner's postwar redesign replaced the old SR, Menshevik and Bolshevik chains.
for branch in ("sr", "menshevik", "bolshevik"):
    check("obsolete republican political chain removed: " + branch,
          not any(focus_id.startswith("NW14_SOV_" + branch + "_long_") for focus_id in focuses))
for obsolete in ("NW14_SOV_constituent_rolls", "NW14_SOV_republican_congress"):
    check("obsolete republican focus removed: " + obsolete, obsolete not in focuses)

for focus_id, expected in protected.items():
    actual = [vals(block, "focus") for block in vals(focuses[focus_id], "prerequisite")]
    check(focus_id + ": approved prerequisite retained", actual == [[expected]])

states = list((MOD / "history/states").glob("*.txt"))
check("1081 state files present", len(states) == 1081)

for folder, width, height in [("", 82, 52), ("medium", 41, 26), ("small", 10, 7)]:
    for name in ("NW_POLISH_KINGDOM", "NW_FINNISH_DUCHY", "FIN_democratic"):
        path = MOD / "gfx/flags" / folder / (name + ".tga")
        header = path.read_bytes()[:18]
        check(
            (folder or "large") + "/" + name + ": uncompressed truecolor TGA and size",
            header[2] == 2
            and int.from_bytes(header[12:14], "little") == width
            and int.from_bytes(header[14:16], "little") == height,
        )

localisation_files = sorted((MOD / "localisation").rglob("*.yml"))
localisation_keys = {}
key_pattern = re.compile(r"^\s{1,2}([^\s:#]+):\d*\s")
for path in localisation_files:
    raw = path.read_bytes()
    check(path.relative_to(MOD).as_posix() + ": UTF-8 BOM", raw.startswith(b"\xef\xbb\xbf"))
    text = raw.decode("utf-8-sig")
    language = "english" if "english" in path.parts else "russian"
    check(path.relative_to(MOD).as_posix() + ": language header", text.startswith("l_" + language + ":"))
    if language != "russian":
        continue
    for line_number, line in enumerate(text.splitlines(), 1):
        match = key_pattern.match(line)
        if not match:
            continue
        key = match.group(1)
        if key in localisation_keys:
            warnings.append(
                {
                    "kind": "duplicate localisation key",
                    "key": key,
                    "first": localisation_keys[key],
                    "again": f"{path.relative_to(MOD).as_posix()}:{line_number}",
                }
            )
        else:
            localisation_keys[key] = f"{path.relative_to(MOD).as_posix()}:{line_number}"

print(
    json.dumps(
        {
            "game_executed": False,
            "passed_checks": len(checks),
            "focus_count": len(focuses),
            "trees": {tree_id: len(vals(tree, "focus")) for tree_id, tree in trees.items()},
            "state_count": len(states),
            "localisation_files": len(localisation_files),
            "localisation_keys": len(localisation_keys),
            "warnings": warnings,
            "limitations": [
                "Static source check only; this is not a rendered HOI4 view or engine run.",
                "DLC equipment behavior still requires a clean in-game matrix test.",
            ],
        },
        ensure_ascii=False,
        indent=2,
    )
)

