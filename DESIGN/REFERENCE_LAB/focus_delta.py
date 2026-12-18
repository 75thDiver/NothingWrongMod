"""Compare the scripted structure of every declared focus to the local game."""

from atlas import STEAM, IDS, FOCUS, blocks, first, textof
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import csv
import hashlib
import re


def signature(text):
    # Preserve literals and order. Whitespace outside quoted text and comments is irrelevant.
    parts = re.findall(r'#[^\n]*|"(?:[^"\\]|\\.)*"|[^\s{}="#]+|[{}=]', text)
    return hashlib.sha256(
        "\0".join(x for x in parts if not x.startswith("#")).encode()
    ).digest()


def definitions(text):
    deps = defaultdict(list)
    for k, i, j, f, stack in blocks(text):
        if (
            stack
            and stack[-1][0] in FOCUS
            and k in ("prerequisite", "mutually_exclusive")
        ):
            deps[stack[-1][1]].append(
                (k, tuple(v for name, v in f if name == "focus" and v))
            )
        if k not in FOCUS or not first(f, "id"):
            continue
        links = tuple(deps.pop(i, []))
        layout = tuple(first(f, a) for a in ("relative_position_id", "x", "y"))
        yield first(f, "id"), (signature(text[i:j]), links, layout)


def compare(root, base, index=False):
    for path in sorted((root / "common/national_focus").rglob("*.txt")):
        counts = Counter()
        for key, row in definitions(textof(path.read_bytes())):
            counts["total"] += 1
            if index:
                base[key].add(row)
            elif key not in base:
                counts["new_id"] += 1
            elif row in base[key]:
                counts["same"] += 1
            else:
                counts["changed"] += 1
                counts["changed_links"] += all(b[1] != row[1] for b in base[key])
                counts["changed_coordinates"] += all(b[2] != row[2] for b in base[key])
            incoming = [v for k, v in row[1] if k == "prerequisite"]
            counts["no_prereq"] += not incoming
            counts["merge"] += len(incoming) > 1
            counts["alternative"] += any(len(v) > 1 for v in incoming)
            counts["mixed"] += len(incoming) > 1 and any(len(v) > 1 for v in incoming)
        if counts:
            yield path.relative_to(root), counts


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
    base = defaultdict(set)
    keys = "total new_id same changed changed_links changed_coordinates no_prereq merge alternative mixed".split()
    with args.out.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["project", "file"] + keys)
        for k, r in roots.items():
            if not (r / "common").is_dir():
                raise SystemExit(f"Missing {k}: {r}")
            for p, c in compare(r, base, k == "V"):
                w.writerow([k, p] + [c[x] for x in keys])
