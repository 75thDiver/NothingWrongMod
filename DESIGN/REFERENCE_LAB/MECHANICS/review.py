"""Read-only checks specific to Nothing Wrong. Run from any path."""

import ast, csv, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from survey import PROJECT, arguments, files, blocks, first, kind, EVENTS, FOCUS
from lookup import entries, pattern


def save(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def event_bodies(text):
    return {
        first(f, "id"): re.sub(r"\s+", " ", text[i:j])
        for k, i, j, f, stack in blocks(text)
        if k in EVENTS and not stack and first(f, "id")
    }


def main():
    parser = arguments()
    parser.add_argument("--out", required=True, type=Path)
    a = parser.parse_args()
    o = a.out
    o.mkdir(exist_ok=True, parents=True)
    stats = Counter()
    refs = defaultdict(Counter)
    focus = {}
    loc = defaultdict(list)
    replacements = []
    markers = re.compile(r"\b[Nn][Ww]\d+[a-zA-Z0-9_]*\b")
    deps = defaultdict(set)
    defs = defaultdict(list)
    event_ids = defaultdict(list)
    event_refs = defaultdict(set)
    namespaces = set()
    for p in list(files(PROJECT, "NW")) + sorted((PROJECT / "tools").glob("*.py")):
        rel = p.relative_to(PROJECT)
        group = rel.parts[0]
        if p.suffix.lower() not in {
            ".txt",
            ".asset",
            ".gfx",
            ".gui",
            ".yml",
            ".py",
            ".mod",
        }:
            continue
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        cat = kind(rel)
        if group == "events" and (a.game / rel).is_file():
            before = event_bodies(
                (a.game / rel).read_text(encoding="utf-8-sig", errors="replace")
            )
            after = event_bodies(txt)
            same = sum(after.get(k) == v for k, v in before.items())
            replacements.append(
                (
                    str(rel),
                    len(before),
                    len(after),
                    same,
                    len(before.keys() - after.keys()),
                    len(after.keys() - before.keys()),
                    len(after.keys() & before.keys()) - same,
                )
            )
        ids = markers.findall(txt)
        if ids:
            refs[str(rel)].update(ids)
            stats["files." + group] += 1
        if rel.parts[:2] == ("localisation", "russian"):
            for i, line in enumerate(txt.splitlines(), 1):
                m = re.match(r'\s*([^\s#:]+):\d*\s*"', line)
                if m:
                    loc[m[1]].append((str(rel), i))
        if group not in ("events", "common", "history"):
            continue
        if group == "events":
            namespaces.update(re.findall(r"(?m)^\s*add_namespace\s*=\s*(\w+)", txt))
        for k, i, j, f, stack in blocks(txt):
            if k in EVENTS and (eid := first(f, "id")):
                if not stack and group == "events":
                    event_ids[eid].append(str(rel))
                elif stack:
                    event_refs[eid].add(str(rel))
            if (
                k in FOCUS
                and cat == "common/national_focus"
                and (name := first(f, "id"))
            ):
                stats[k] += 1
                match = re.match(r"NW\d+", name)
                stats[
                    "prefix."
                    + (
                        match[0]
                        if match
                        else "NW_" if name.startswith("NW_") else "other"
                    )
                ] += 1
                focus[name] = (rel, k)
            if not stack and cat in (
                "common/scripted_effects",
                "common/scripted_triggers",
            ):
                defs[k].append(str(rel))
            for key, v in f:
                if key in EVENTS and v:
                    event_refs[v].add(str(rel))
                if (
                    key
                    in {
                        "has_completed_focus",
                        "complete_national_focus",
                        "uncomplete_national_focus",
                        "relative_position_id",
                        "focus",
                        "shared_focus",
                    }
                    and v
                    and v.startswith("NW")
                ):
                    deps[v].add(str(rel))
    save(
        o / "overrides.csv",
        "file vanilla_ids mod_ids unchanged missing_in_mod added changed",
        sorted(replacements),
    )
    save(
        o / "prefixes.csv",
        "file tokens unique examples",
        [
            (file, sum(c.values()), len(c), " ".join(list(c)[:3]))
            for file, c in sorted(refs.items())
        ],
    )
    by_id = defaultdict(list)
    for file, hits in refs.items():
        for token in hits:
            target = token[:-5] if token.endswith("_desc") else token
            if target in focus:
                by_id[target].append(file)
    save(
        o / "focus_ids.csv",
        "id kind source related_files",
        [
            (key, t, str(path), " | ".join(sorted(set(by_id[key]) - {str(path)})))
            for key, (path, t) in sorted(focus.items())
            if re.match(r"^NW\d+", key)
        ],
    )
    problems = []
    for eid, paths in sorted(event_ids.items()):
        if len(paths) > 1:
            problems.append(("duplicate_event", eid, " ".join(paths)))
        if eid.lower().startswith("nw") and eid.split(".")[0] not in namespaces:
            problems.append(("undeclared_namespace", eid, " ".join(paths)))
    for eid in sorted(event_refs.keys() - event_ids.keys()):
        if eid.lower().startswith("nw"):
            problems.append(("unknown_event", eid, " ".join(sorted(event_refs[eid]))))
    for name in sorted(deps.keys() - focus.keys()):
        problems.append(("unknown_focus", name, " ".join(sorted(deps[name]))))
    for name, paths in sorted(defs.items()):
        if len(paths) > 1:
            problems.append(("multi_definition", name, " ".join(paths)))
    for name, (path, t) in sorted(focus.items()):
        if name.startswith("NW"):
            for key in [name, name + "_desc"]:
                if not loc[key]:
                    problems.append(("absent_key", key, str(path)))
                if len(loc[key]) > 1:
                    problems.append(
                        ("repeated_key", key, " ".join(f"{p}:{i}" for p, i in loc[key]))
                    )
    save(o / "review.csv", "kind id files", problems)
    print(stats, Counter(x[0] for x in problems))
    print("override totals", list(map(sum, list(zip(*replacements))[1:])))
    docs = (a.game / "documentation/modifiers_documentation.md").read_text(
        encoding="utf-8-sig"
    )
    modifiers = set(re.findall(r"^## (\w+)$", docs, re.M))
    skills = PROJECT / ".agents/skills"
    code = ast.parse(
        (skills / "hoi4-modifier-searcher/scripts/search_modifiers.py").read_text()
    )
    db = next(
        ast.literal_eval(n.value)
        for n in ast.walk(code)
        if isinstance(n, ast.Return)
        and isinstance(n.value, ast.Dict)
        and len(n.value.keys) > 5
    )
    documented = list(entries(docs))
    unresolved = [
        key
        for key in db
        if key not in modifiers
        and not any(pattern(key, title, body) for title, _, body, _ in documented)
    ]
    print(
        "modifiers: curated, literal headings, direct matches, unresolved",
        len(db),
        len(modifiers),
        len(modifiers & db.keys()),
        unresolved,
    )

    def skills_report():
        for home in sorted(skills.glob("*/SKILL.md")):
            s = home.read_text(encoding="utf-8-sig")
            linked = re.findall(r"\]\(([^)#]+)\)", s)
            missing = [
                x
                for x in linked
                if not x.startswith(("https:", "http:", "mailto:"))
                and not (home.parent / x).exists()
            ]
            yield [
                home.parent.name,
                len(s.splitlines()),
                len(list(home.parent.rglob("*.py"))),
                len(list((home.parent / "references").rglob("*.md"))),
                len(
                    re.findall(
                        r"(/Users/|[A-Za-z]:\\(?:Users|Games|Steam)|/home/[\w-]+/)", s
                    )
                ),
                len(re.findall(r"\bbsm_", s, re.I)),
                len(missing),
                " ".join(missing),
            ]

    save(
        o / "skills.csv",
        "name lines python references foreign_paths bsm_prefix missing_local_links links",
        skills_report(),
    )


if __name__ == "__main__":
    main()
