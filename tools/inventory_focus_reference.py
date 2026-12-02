"""Export a static focus reference from a local vanilla install and Nothing Wrong."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

from pdx_source import parse, val, vals, walk


VANILLA_FILES = """
germany soviet uk usa france free_france vichy_france italy japan austria spain
hungary hungary_wuw yugoslavia habsburg_joint goe_shared_saadabad_branch generic
""".split()
NW_FILES = ("nw_new_russia_joint", "nw_sov")
FOCUS_KINDS = {"focus", "shared_focus", "joint_focus"}
EFFECT_FIELDS = (
    "completion_reward", "completion_reward_joint_originator",
    "completion_reward_joint_member", "bypass_effect", "select_effect", "on_uncomplete",
)
TRIGGER_FIELDS = (
    "available", "allow_branch", "bypass", "cancel", "historical_ai",
    "ai_will_do", "joint_trigger",
)


def documented_names(game, kind):
    path = game / "documentation" / f"{kind}_documentation.md"
    names = {}
    for section in re.split(r"^## ", path.read_text(encoding="utf-8-sig"), flags=re.M):
        title, _, body = section.partition("\n")
        if re.fullmatch(r"\w+", title):
            scopes = re.search(r"^[*] Supported Scopes: (.*)$", body, re.M)
            names[title] = scopes.group(1).strip() if scopes else ""
    return names


def scripted_names(root):
    names = set()
    for path in (root / "common/scripted_effects").glob("*.txt"):
        body = path.read_text(encoding="utf-8-sig", errors="replace")
        names.update(re.findall(r"^(\w+)\s*=\s*\{", body, re.M))
    return names


def focus_definitions(nodes):
    for node in nodes:
        if node.key == "focus_tree":
            yield from (
                (val(node.value, "id"), entry)
                for entry in node.value
                if entry.key in FOCUS_KINDS and isinstance(entry.value, list)
            )
        elif node.key in FOCUS_KINDS and isinstance(node.value, list):
            yield "", node


def source_blocks(path, body):
    try:
        return parse(body)
    except ValueError as error:
        # The installed Operation Postern file ends with one extra closing brace.
        # Retain original source line numbers and flag this explicit recovery.
        if path.name != "TSR_lingguang_incident_joint_branch.txt" or not body.rstrip().endswith("}"):
            raise
        if str(error) != "Unexpected closing brace":
            raise
        blocks = parse(body.rstrip()[:-1])
        print(f"{path.name}: ignored a trailing unmatched brace for inventory only", file=sys.stderr)
        return blocks


def references(block, key):
    return [[entry.value for entry in group if entry.key == "focus"] for group in vals(block, key)]


def effect_keys(block, field):
    return {
        entry.key
        for group in vals(block, field)
        for entry in walk(group)
        if entry.key
    }


def export(game, output, effects_output=None):
    project = Path(__file__).resolve().parents[1]
    version = json.loads((game / "launcher-settings.json").read_text(encoding="utf-8-sig"))["version"]
    rel = Path("common/national_focus")
    builtin_scopes = documented_names(game, "effects")
    builtin = set(builtin_scopes)
    builtin_triggers = documented_names(game, "triggers")
    vanilla_scripts = scripted_names(game)
    nw_scripts = scripted_names(project) | vanilla_scripts
    all_effects, counts = Counter(), Counter()
    examples = {}
    attributes = defaultdict(Counter)
    total_files = 0

    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow((
            "source", "path", "line", "tree", "kind", "id", "cost", "raw_x", "raw_y",
            "relative_to", "offset_count", "prerequisites", "exclusive", "conditions_and_ai",
            *EFFECT_FIELDS,
        ))
        for label, root, scripts, selected in (
            ("vanilla", game, vanilla_scripts, VANILLA_FILES),
            ("NW", project, nw_scripts, NW_FILES),
        ):
            paths = sorted((root / rel).glob("*.txt")) if label == "vanilla" else [
                root / rel / f"{name}.txt" for name in selected
            ]
            missing = set(selected) - {path.stem for path in paths}
            if missing:
                raise ValueError(f"{root}: missing focus reference files {', '.join(sorted(missing))}")
            for path in paths:
                body = path.read_text(encoding="utf-8-sig")
                nodes = source_blocks(path, body)
                if label == "vanilla":
                    total_files += 1
                    for entry in nodes:
                        if entry.key == "focus_tree":
                            attributes["focus_tree"].update({item.key for item in entry.value if item.key})
                for tree, entry in focus_definitions(nodes):
                    block = entry.value
                    keys = [effect_keys(block, field) for field in EFFECT_FIELDS]
                    if label == "vanilla":
                        counts[entry.key] += 1
                        attributes[entry.key].update({item.key.lower() for item in block if item.key})
                        observed = set().union(*keys) & builtin
                        all_effects.update(observed)
                        for effect in observed:
                            examples.setdefault(effect, (path.relative_to(game).as_posix(), val(block, "id")))
                    if path.stem not in selected:
                        continue
                    prereqs = " AND ".join(
                        f"({' OR '.join(group)})" for group in references(block, "prerequisite") if group
                    )
                    excluded = " | ".join(item for group in references(block, "mutually_exclusive") for item in group)
                    writer.writerow((
                        label, path.relative_to(root).as_posix(), body.count("\n", 0, entry.begin) + 1,
                        tree, entry.key, val(block, "id"), val(block, "cost"), val(block, "x"),
                        val(block, "y"), val(block, "relative_position_id"), len(vals(block, "offset")),
                        prereqs, excluded,
                        ", ".join(field for field in TRIGGER_FIELDS if vals(block, field)),
                        *(", ".join(sorted(items & (builtin | scripts))) for items in keys),
                    ))

    if effects_output is not None:
        with effects_output.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("effect", "vanilla_focus_definitions", "documented_scopes", "example_file", "example_id"))
            for effect, count in sorted(all_effects.items(), key=lambda entry: (-entry[1], entry[0])):
                writer.writerow((effect, count, builtin_scopes[effect], *examples[effect]))

    return {
        "version": version, "files": total_files, "focus_counts": counts,
        "documented_effects": len(builtin), "documented_triggers": len(builtin_triggers),
        "vanilla_attributes": attributes, "vanilla_effect_occurrences": all_effects,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("vanilla", type=Path, help="Root of the local HOI4 installation")
    cli.add_argument("csv", type=Path, help="CSV output")
    cli.add_argument("--effects-csv", type=Path, help="Optional built-in effect index CSV")
    args = cli.parse_args()
    print(json.dumps(export(args.vanilla, args.csv, args.effects_csv), indent=2, ensure_ascii=False))
