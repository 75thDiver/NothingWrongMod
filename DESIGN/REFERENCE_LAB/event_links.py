"""Per-file index of direct event continuations. Does not execute triggers."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from atlas import STEAM, IDS, EVENTS, blocks, first, textof


def inspect(text):
    pending = []
    for k, i, j, f, stack in blocks(text):
        if not stack:
            if k in EVENTS and first(f, "id"):
                yield first(f, "id"), first(f, "hidden") == "yes", pending
            pending = []
            continue
        if stack[0][0] not in EVENTS:
            continue
        if any(
            s[0] in ("effect_tooltip", "custom_effect_tooltip") for s in stack
        ) or k in ("effect_tooltip", "custom_effect_tooltip"):
            continue
        if k in EVENTS and first(f, "id"):
            pending.append(
                (
                    first(f, "id"),
                    any(
                        u in ("days", "hours", "months", "random_days", "random_hours")
                        for u, v in f
                    ),
                )
            )
        pending.extend((v, False) for u, v in f if u in EVENTS and v)


def project(root):
    stats = defaultdict(Counter)
    loc = defaultdict(set)
    edges = []
    for p in sorted((root / "events").rglob("*.txt")):
        path = str(p.relative_to(root))
        for eid, hidden, links in inspect(textof(p.read_bytes())):
            loc[eid].add(path)
            s = stats[path]
            s["events"] += 1
            s["hidden"] += hidden
            s["sources"] += bool(links)
            s["branching"] += len({v for v, t in links}) > 1
            for dest, delay in links:
                s["calls"] += 1
                s["delayed"] += delay
                s["self"] += dest == eid
                edges.append((path, dest))
    for path, dest in edges:
        if not loc[dest]:
            stats[path]["not_local"] += 1
        elif path not in loc[dest]:
            stats[path]["other_file"] += 1
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=STEAM / "common/Hearts of Iron IV")
    parser.add_argument(
        "--workshop", type=Path, default=STEAM / "workshop/content/394360"
    )
    parser.add_argument("--md", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    roots = {"V": args.game, **{k: args.workshop / str(i) for k, i in IDS.items()}}
    if args.md:
        roots["MD"] = args.md
    keys = "events hidden sources branching calls delayed self other_file not_local".split()
    with args.out.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["project", "file"] + keys)
        for k, r in roots.items():
            if not (r / "common").is_dir():
                raise SystemExit(f"Missing {k}: {r}")
            for p, c in project(r).items():
                w.writerow([k, p] + [c[x] for x in keys])
