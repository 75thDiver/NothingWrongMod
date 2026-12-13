"""Build the two detailed HOI4 reference CSVs from an installed game."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
WIKI = "https://hoi4.paradoxwikis.com/"
SECTION = re.compile(r"^## (.+)$", re.MULTILINE)
HTML_ID = re.compile(r'<span id="([^"]+)"></span>')
LOC_LINE = re.compile(r'^\s*([\w.]+):\d*\s+"((?:[^"\\]|\\.)*)"', re.MULTILINE)
ASSIGNMENT = re.compile(r"\b([a-zA-Z_][\w.]*)\s*=\s*(-?\d+(?:\.\d+)?)\b")
FENCED = re.compile(r"^```[^\n]*\n(.*?)^```", re.MULTILINE | re.DOTALL)


def load(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


def sections(document):
    heads = list(SECTION.finditer(document))
    for index, match in enumerate(heads):
        end = heads[index + 1].start() if index + 1 < len(heads) else len(document)
        yield match[1].strip(), document[match.end():end].strip()


def field(body, key):
    match = re.search(rf"^\* (?:\*\*)?{key}(?:\*\*)?:\s*(.+)$", body, re.MULTILINE)
    return match[1].strip() if match else ""


def wiki_modifier_url(name):
    if re.fullmatch(r"[a-z0-9_]+", name):
        return f"{WIKI}Modifiers#{name}"
    return f"{WIKI}Modifiers#List_of_modifiers"


def build_effects(document):
    for name, body in sections(document):
        scope = field(body, "Supported Scopes")
        if not scope:
            continue
        targets = field(body, "Supported Targets")
        code_blocks = FENCED.findall(body)
        description, _, arguments = (code_blocks[0].strip() if code_blocks else "").partition("\n")
        notes = FENCED.sub("", body)
        notes = re.sub(r"^\* Supported (?:Scopes|Targets):.*$", "", notes, flags=re.MULTILINE).strip()
        yield {
            "effect": name,
            "scope": scope,
            "targets": targets,
            "description_engine": description,
            "arguments_and_examples_engine": "\n\n".join(filter(None, [arguments, *code_blocks[1:]])),
            "notes_engine": notes,
            "engine_reference": f"documentation/effects_documentation.md#{name}",
            "wiki_reference": f"{WIKI}Effect#{name}",
        }


def modifier_index(document):
    scopes = defaultdict(list)
    for title, body in sections(document):
        if not title.startswith("Modifiers for scope "):
            continue
        scope = title.removeprefix("Modifiers for scope ")
        for anchor in re.findall(r"^\* \[.*?\]\(#([^)]*)\)", body, flags=re.MULTILINE):
            scopes[anchor].append(scope)
    return scopes


def load_modifier_localisation(game):
    loc = {}
    paths = sorted((game / "localisation/russian").glob("*modifier*.yml"))
    for path in paths:
        loc.update(LOC_LINE.findall(load(path)))
    return loc


def modifier_localisation(name, loc):
    direct = f"MODIFIER_{name.upper()}"
    tt = loc.get(f"{name}_tt", "")
    candidates = [direct, f"{direct}_LIMIT", *re.findall(r"\$(MODIFIER_[A-Z0-9_]+)\$", tt)]
    for key in candidates:
        if key in loc:
            return loc[key], loc.get(f"{key}_DESC", "")
    return "", ""


def vanilla_examples(game, names):
    examples = {}
    for directory in ("ideas", "country_leader", "dynamic_modifiers", "modifiers", "occupation_laws", "decisions"):
        for path in sorted((game / "common" / directory).glob("*.txt")):
            for lineno, line in enumerate(load(path).splitlines(), 1):
                for match in ASSIGNMENT.finditer(line.split("#", 1)[0]):
                    key = match[1]
                    if key in names and key not in examples:
                        examples[key] = (f"{key} = {match[2]}", f"{path.relative_to(game)}:{lineno}")
    return examples


def build_modifiers(document, game):
    scopes = modifier_index(document)
    loc = load_modifier_localisation(game)
    definitions = [(heading, body) for heading, body in sections(document) if field(body, "Categories")]
    names = {HTML_ID.sub("", heading) for heading, _ in definitions}
    examples = vanilla_examples(game, names)
    for heading, body in definitions:
        match = HTML_ID.search(heading)
        name = HTML_ID.sub("", heading)
        anchor = match[1] if match else name.replace(" ", "-").lower()
        label, loc_description = modifier_localisation(name, loc)
        format_line = next((line[2:] for line in body.splitlines() if line.startswith("* ") and not line.startswith("* **")), "")
        example, reference = examples.get(name, ("", ""))
        yield {
            "modifier": name,
            "scope_index_engine": ", ".join(scopes.get(anchor, ())),
            "categories_engine": field(body, "Categories"),
            "numeric_display_format": format_line,
            "label_ru": label,
            "description": field(body, "Description") or loc_description or label,
            "modified_types_engine": field(body, "Modified types"),
            "example_vanilla": example,
            "example_reference": reference,
            "engine_reference": f"documentation/modifiers_documentation.md#{anchor}",
            "wiki_reference": wiki_modifier_url(name),
        }


def write_table(name, rows):
    rows = list(rows)
    with (ROOT / "DESIGN" / name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Hearts of Iron IV installation directory")
    args = parser.parse_args()
    docs = args.game / "documentation"
    write_table("HOI4_EFFECTS_REFERENCE.csv", build_effects(load(docs / "effects_documentation.md")))
    write_table("HOI4_MODIFIERS_REFERENCE.csv", build_modifiers(load(docs / "modifiers_documentation.md"), args.game))


if __name__ == "__main__":
    main()
