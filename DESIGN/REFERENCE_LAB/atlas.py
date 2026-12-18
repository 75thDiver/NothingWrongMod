"""Offline HOI4 source atlas. Read-only towards game and Workshop installations."""

import argparse
import csv
import hashlib
import multiprocessing
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re

STEAM = Path.home() / ".local/share/Steam/steamapps"
IDS = dict(
    KX=2076426030,
    TGWR=3365515312,
    RT56=820260968,
    TNO=2438003901,
    TFR=3350890356,
    EAW=1826643372,
    OWB=2265420196,
    KR=1521695605,
    CWIC=1458561226,
    AUS=3628341830,
    CZE=3294016634,
    YUG=3754454429,
    GUIDE=3495492881,
    KXRU=3042419782,
)
EVENTS = {
    "country_event",
    "news_event",
    "state_event",
    "unit_leader_event",
    "operative_leader_event",
}
FOCUS = {"focus", "shared_focus", "joint_focus"}
# A skim of braces and assignments, no execution or evaluation of mod code.
TOKEN = re.compile(
    r'#[^\n]*|"(?:[^"\\]|\\.)*"|([\w.@:$\-^]+)\s*=\s*(\{|"(?:[^"\\]|\\.)*"|[^\s{}#"]+)|[{}]'
)


def blocks(text):
    """Emit (key, opening offset, closing offset, direct fields, ancestors)."""
    stack = []
    for m in TOKEN.finditer(text):
        k, v = m.groups()
        if v == "{" or m[0] == "{":
            if stack:
                stack[-1][2].append((k, None))
            stack.append((k or "", m.start(), []))
        elif m[0] == "}":
            if not stack:
                continue
            k, start, fields = stack.pop()
            yield k, start, m.end(), fields, stack
        elif k and stack:
            stack[-1][2].append((k, v.strip('"')))


def first(fields, key):
    return next((v for k, v in fields if k == key and v), "")


def textof(b):
    return b.decode("utf-8-sig", errors="replace")


def paths(root):
    for base in (
        "common",
        "events",
        "history",
        "interface",
        "country_metadata",
        "map",
        "scenario_templates",
        "tutorial",
    ):
        for p in sorted((root / base).rglob("*")):
            if (
                p.suffix.lower() in {".txt", ".lua", ".gui", ".gfx", ".asset"}
                and p.is_file()
                and not p.is_symlink()
            ):
                yield p.relative_to(root)


def kind(path):
    if path.parts[:3] == ("common", "decisions", "categories"):
        return "common/decisions/categories"
    return (
        "/".join(path.parts[:2])
        if len(path.parts) > 2 and path.parts[0] != "events"
        else path.parts[0]
    )


def tags(text, category):
    for k, i, j, f, stack in blocks(text):
        if not stack and category in (
            "common/scripted_effects",
            "common/scripted_triggers",
            "common/dynamic_modifiers",
            "common/decisions/categories",
        ):
            yield k, i, j
        elif not stack and category == "common/scripted_localisation":
            yield first(f, "name") or k, i, j
        elif k == "focus_tree" and category == "common/national_focus":
            yield first(f, "id"), i, j
        elif not stack and k in EVENTS:
            yield first(f, "id"), i, j
        elif k in FOCUS and category == "common/national_focus":
            yield first(f, "id"), i, j
        elif len(stack) == 1 and category in (
            "common/decisions",
            "common/scripted_guis",
            "common/on_actions",
        ):
            yield k, i, j
        elif len(stack) == 2 and category == "common/ideas":
            yield k, i, j
        elif category.split("/")[0] == "interface" and first(f, "name"):
            yield first(f, "name"), i, j


def scan(task):
    name, root, base = task
    same = set(base.values())
    dirs = defaultdict(Counter)
    details = []
    for rel in paths(root):
        cat = kind(rel)
        b = (root / rel).read_bytes()
        digest = hashlib.sha256(b).digest()
        status = (
            "base"
            if name == "V"
            else "equal" if digest in same else "override" if rel in base else "other"
        )
        rec = dirs[cat]
        rec[status] += 1
        rec["bytes"] += len(b)
        if status == "equal":
            continue
        if rel.suffix.lower() in (".gfx", ".asset", ".lua") or rel.parts[0] == "map":
            continue
        s = textof(b)
        c = Counter()
        for k, a, z, f, stk in blocks(s):
            if k in FOCUS and cat == "common/national_focus" and first(f, "id"):
                c["focus"] += 1
                keys = [u for u, v in f]
                c["join"] += keys.count("prerequisite") > 1
                c["alt"] += "mutually_exclusive" in keys
                c["visibility"] += "allow_branch" in keys
                c["relative"] += "relative_position_id" in keys
                c["on_select"] += "select_effect" in keys
                c["bypass"] += "bypass" in keys
                c["gated"] += "available" in keys
            if (
                cat == "common/national_focus"
                and k == "prerequisite"
                and sum(x == "focus" for x, v in f) > 1
            ):
                c["or_group"] += 1
            if k in EVENTS and not stk and rel.parts[0] == "events" and first(f, "id"):
                c["event"] += 1
                opts = sum(x == "option" for x, v in f)
                c["multi"] += opts > 1
                c["hidden"] += first(f, "hidden") == "yes"
                c["triggered"] += first(f, "is_triggered_only") == "yes"
                c["options"] += opts
            if not stk and cat in (
                "common/scripted_effects",
                "common/scripted_triggers",
                "common/dynamic_modifiers",
            ):
                c[cat.split("/")[1]] += 1
            if len(stk) == 1 and cat == "common/scripted_guis":
                c["gui"] += 1
            if len(stk) == 1 and cat == "common/decisions":
                c["decisions"] += 1
                c["timeout"] += any(x == "timeout_effect" for x, v in f)
            if k in ("effect_tooltip", "custom_effect_tooltip") or any(
                t[0] == "effect_tooltip" for t in stk
            ):
                continue
            if k in EVENTS and stk and first(f, "id"):
                c["calls"] += 1
                c["delayed"] += any(
                    x in ("days", "hours", "months", "random_days") for x, v in f
                )
            c["calls"] += sum(u in EVENTS and bool(v) for u, v in f)
            if k in (
                "random_list",
                "random",
                "for_each_loop",
                "for_each_scope_loop",
                "while",
                "meta_effect",
                "meta_trigger",
                "add_dynamic_modifier",
                "activate_mission",
            ):
                c[k] += 1
        rec.update(c)
        if (
            c["event"]
            or c["focus"]
            or c["decisions"]
            or c["gui"]
            or c["scripted_effects"]
            or c["scripted_triggers"]
        ):
            details.append((name, str(rel), status, digest.hex()[:16], c))
    print(name, sum(r["focus"] for r in dirs.values()), flush=True)
    return name, dirs, details


METRICS = "focus join or_group alt visibility relative on_select bypass gated event multi options hidden triggered calls delayed scripted_effects scripted_triggers dynamic_modifiers gui decisions timeout random_list random for_each_loop for_each_scope_loop while meta_effect meta_trigger add_dynamic_modifier activate_mission".split()


def report(roots, out, jobs):
    base = {
        p: hashlib.sha256((roots["V"] / p).read_bytes()).digest()
        for p in paths(roots["V"])
    }
    for key, p in roots.items():
        if not (p / "common").is_dir():
            raise SystemExit(f"Missing {key}: {p}")
    out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(
        jobs, mp_context=multiprocessing.get_context("spawn")
    ) as pool, (out / "folders.csv").open("w", encoding="utf-8-sig") as f, (
        out / "systems.csv"
    ).open(
        "w", encoding="utf-8-sig"
    ) as g:
        w = csv.writer(f, lineterminator="\n")
        h = csv.writer(g, lineterminator="\n")
        cols = ["base", "equal", "override", "other", "bytes"] + METRICS
        w.writerow(["project", "folder"] + cols)
        h.writerow(["project", "file", "status", "sha256_16"] + METRICS)
        for key, dirs, detail in pool.map(
            scan, [(k, p, base) for k, p in roots.items()]
        ):
            for d, c in sorted(dirs.items()):
                w.writerow([key, d] + [c[x] for x in cols])
            for k, p, status, sha, c in detail:
                h.writerow([k, p, status, sha] + [c[x] for x in METRICS])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game", type=Path, default=STEAM / "common/Hearts of Iron IV")
    ap.add_argument("--workshop", type=Path, default=STEAM / "workshop/content/394360")
    ap.add_argument("--md", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument(
        "--report", type=Path, help="directory for folders.csv and systems.csv"
    )
    ap.add_argument("--project", help="name or workshop id")
    match = ap.add_mutually_exclusive_group()
    match.add_argument("--id", help="exact block name or event/focus id")
    ap.add_argument("--file", help="one source file relative to the project")
    match.add_argument("--refs", help="literal occurrences, including comments")
    ap.add_argument("--lines", type=int, default=50)
    args = ap.parse_args()
    roots = {"V": args.game, **{k: args.workshop / str(i) for k, i in IDS.items()}}
    if args.md:
        roots["MD"] = args.md
    if args.report:
        if args.project:
            if args.project not in roots:
                ap.error("Unknown source. Supply --md for MD.")
            roots = {"V": args.game, args.project: roots[args.project]}
        report(roots, args.report, args.jobs)
    elif args.project and (args.id or args.refs):
        root = roots.get(args.project)
        if args.project.isdigit():
            root = args.workshop / args.project
        if not root or not root.is_dir():
            ap.error("Unknown source. Supply --md for Millennium Dawn.")
        count = 0
        for p in ([Path(args.file)] if args.file else paths(root)):
            if p.is_absolute() or not (root / p).resolve().is_relative_to(
                root.resolve()
            ):
                ap.error("File outside project")
            if not (root / p).is_file():
                ap.error(f"Not a file: {p}")
            b = (root / p).read_bytes()
            if (args.id or args.refs).encode() not in b:
                continue
            s = textof(b)
            if args.refs:
                for i, l in enumerate(s.splitlines(), 1):
                    if args.refs in l:
                        print(f"{p}:{i} {l.strip()[:240]}")
                        count += 1
            else:
                for key, a, z in tags(s, kind(p)):
                    if key != args.id:
                        continue
                    ls = s[a:z].splitlines()
                    print(p, s.count("\n", 0, a) + 1, "lines", len(ls))
                    print("\n".join(ls[: args.lines]))
                    if len(ls) > args.lines:
                        print("…")
                    count += 1
        if not count:
            raise SystemExit("No matches")
    else:
        ap.error("Supply --report DIR or --project KEY and --id/--refs")
