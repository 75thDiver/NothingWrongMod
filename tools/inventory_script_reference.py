"""Inventory HOI4 events, script definitions and the installed engine's documentation."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

from pdx_source import atom, parse, val, vals, walk


EVENT_KINDS = {"country_event", "state_event", "news_event", "unit_leader_event", "operative_leader_event"}
SCRIPT_PATHS = {
    "scripted_effect": "common/scripted_effects",
    "scripted_trigger": "common/scripted_triggers",
    "scripted_localisation": "common/scripted_localisation",
    "scripted_gui": "common/scripted_guis",
    "on_action": "common/on_actions",
    "dynamic_modifier": "common/dynamic_modifiers",
    "static_modifier": "common/modifiers",
    "modifier_definition": "common/modifier_definitions",
    "opinion_modifier": "common/opinion_modifiers",
    "mtth": "common/mtth",
    "script_constant_group": "common/script_constants",
    "collection_definition": "common/collections",
}
LEGACY_MODIFIERS = {
    "common/event_modifiers.txt": "legacy_event_modifier",
    "common/triggered_modifiers.txt": "legacy_triggered_modifier",
}


def read_source(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252")


def joined(items):
    return " | ".join(sorted(set(filter(None, items))))


def atoms(block, field):
    return [atom(value) for value in vals(block, field) if isinstance(value, str)]


def blocks(block, key):
    return [value for value in vals(block, key) if isinstance(value, list)]


def headings(game, filename):
    documentation = read_source(game / "documentation" / f"{filename}_documentation.md")
    for section in re.split(r"^## ", documentation, flags=re.M):
        name, _, body = section.partition("\n")
        if re.fullmatch(r"[\w@.:-]+", name):
            yield name, body


def documentation_rows(game):
    for kind in ("effects", "triggers", "modifiers"):
        for name, body in headings(game, kind):
            metadata = {}
            for label in ("Supported Scopes", "Supported Targets", "Categories"):
                match = re.search(rf"^\* (?:\*\*)?{label}(?:\*\*)?:(.*)$", body, re.M)
                metadata[label] = match[1].strip() if match else ""
            yield kind, name, *metadata.values(), f"documentation/{kind}_documentation.md#{name}"
    path = "documentation/dynamic_variables_documentation.md"
    scope = ""
    for line in read_source(game / path).splitlines():
        if line.startswith("## Dynamic variables for scope "):
            scope = line.removeprefix("## Dynamic variables for scope ")
        elif scope and line.startswith("### "):
            name = line.removeprefix("### ")
            yield "dynamic_variables", name, scope, "", "", f"{path}#{name}"


def read_definitions(path, failures):
    source = read_source(path)
    try:
        return source, parse(source)
    except ValueError as error:
        failures[str(path)] = str(error)
        return source, []


def export_events(roots, engine_effects, target, failures):
    fields = ("source", "file", "line", "kind", "id", "title_keys", "options", "option_name_keys",
              "event_fields", "option_fields", "is_triggered_only", "major", "hidden", "fire_only_once",
              "outgoing_event_ids", "effects_in_immediate_options_after")
    stats = Counter()
    with target.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        for origin, root in roots:
            effect_names = engine_effects | set(scripted_effect_names(root, failures))
            for path in sorted((root / "events").glob("*.txt")):
                stats[origin, "files"] += 1
                source, nodes = read_definitions(path, failures)
                for entry in nodes:
                    if entry.key not in EVENT_KINDS or not isinstance(entry.value, list):
                        continue
                    body = entry.value
                    options = blocks(body, "option")
                    actions = blocks(body, "immediate") + options + blocks(body, "after")
                    action_nodes = [child for action in actions for child in walk(action)]
                    outgoing = [val(child.value, "id") if isinstance(child.value, list) else atom(child.value)
                                for child in action_nodes if child.key in EVENT_KINDS]
                    titles = atoms(body, "title") + [val(group, "text") for group in blocks(body, "title")]
                    stats[origin, entry.key] += 1
                    writer.writerow((
                        origin, path.relative_to(root).as_posix(), source.count("\n", 0, entry.begin) + 1,
                        entry.key, val(body, "id"), joined(titles), len(options),
                        joined(name for option in options for name in atoms(option, "name")),
                        joined(child.key for child in body), joined(child.key for option in options for child in option),
                        *(val(body, flag) for flag in ("is_triggered_only", "major", "hidden", "fire_only_once")),
                        joined(outgoing), joined(child.key for child in action_nodes if child.key in effect_names),
                    ))
    return stats


def scripted_effect_names(root, failures):
    for path in sorted((root / "common/scripted_effects").glob("*.txt")):
        _, nodes = read_definitions(path, failures)
        yield from (node.key for node in nodes if node.key and isinstance(node.value, list))


def named_entries(kind, nodes):
    wrappers = {"scripted_gui": "scripted_gui", "on_action": "on_actions"}
    if kind in wrappers:
        nodes = [child for node in nodes if node.key == wrappers[kind] and isinstance(node.value, list)
                 for child in node.value]
    for node in nodes:
        if not node.key or not isinstance(node.value, list):
            continue
        name = val(node.value, "name") if kind == "scripted_localisation" else node.key
        if name:
            yield name, node


def export_definitions(roots, target, failures):
    stats = Counter()
    with target.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("source", "kind", "name", "file", "line", "top_level_fields"))
        for origin, root in roots:
            for kind, directory in SCRIPT_PATHS.items():
                for path in sorted((root / directory).glob("*.txt")):
                    stats.update(write_definitions(writer, origin, root, kind, path, failures))
            for relative_path, kind in LEGACY_MODIFIERS.items():
                path = root / relative_path
                if path.is_file():
                    stats.update(write_definitions(writer, origin, root, kind, path, failures))
    return stats


def write_definitions(writer, origin, root, kind, path, failures):
    source, nodes = read_definitions(path, failures)
    for name, node in named_entries(kind, nodes):
        writer.writerow((origin, kind, name, path.relative_to(root).as_posix(),
                         source.count("\n", 0, node.begin) + 1, joined(child.key for child in node.value)))
        yield origin, kind


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("vanilla", type=Path, help="Root of the installed Hearts of Iron IV")
    cli.add_argument("output", type=Path, help="Existing folder for the three CSV files")
    args = cli.parse_args()
    game = args.vanilla
    roots = (("vanilla", game), ("NW", Path(__file__).resolve().parents[1]))
    version = json.loads(read_source(game / "launcher-settings.json"))["version"]
    builtins = list(documentation_rows(game))
    effects = {name for kind, name, *_ in builtins if kind == "effects"}
    failures = {}
    with (args.output / "HOI4_ENGINE_SCRIPT_INDEX.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("kind", "name", "documented_scopes", "documented_targets", "modifier_categories", "docs_section"))
        writer.writerows(builtins)
    events = export_events(roots, effects, args.output / "VANILLA_AND_NW_EVENT_INVENTORY.csv", failures)
    scripts = export_definitions(roots, args.output / "VANILLA_AND_NW_SCRIPT_INVENTORY.csv", failures)
    print(json.dumps({
        "version": version,
        "documentation": Counter(kind for kind, *_ in builtins),
        "events": {f"{origin}.{kind}": count for (origin, kind), count in events.items()},
        "scripts": {f"{origin}.{kind}": count for (origin, kind), count in scripts.items()},
        "parse_errors": failures,
    }, indent=2))
    for path, error in failures.items():
        print(f"{path}: {error}", file=sys.stderr)
    # This vanilla file is missing a closing brace in Operation Postern.
    # Inventory all other files and report the omission without rewriting source.
    known_omission = str(game / "common/scripted_guis/AST_cabinet_trust_scripted_gui.txt")
    return any(path != known_omission or error != "Unclosed block" for path, error in failures.items())


if __name__ == "__main__":
    raise SystemExit(main())
