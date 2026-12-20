"""Index HOI4 scripts under the mod's same-path overlay, without running the game.

This is a source inventory. A reference can be a condition or a dispatch.
It does not evaluate conditions, expand macros or assume all DLC are enabled.
"""

import argparse
import csv
import os
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from pdx_source import atom, parse, val, walk

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("events", "common", "history", "interface", "map", "tutorial", "portraits")
EXT = {".txt", ".lua", ".gui", ".gfx", ".asset", ".csv"}
COMMENTS = re.compile(r"#[^\n]*")
REFERENCE = re.compile(r"(?<![\w.])([a-zA-Z_]\w*\.\d+)(?![\w.])")
NEVER = re.compile(r"trigger\s*=\s*\{\s*always\s*=\s*no\s*\}", re.I)
EVENT = {
    "country_event",
    "news_event",
    "state_event",
    "unit_leader_event",
    "operative_leader_event",
}


def inventory(base):
    for d in FOLDERS:
        for path in sorted((base / d).rglob("*")):
            if path.suffix.lower() in EXT and path.is_file():
                yield path.relative_to(base).as_posix(), path.read_bytes()


def decode(raw):
    return raw.decode("utf-8-sig", errors="replace")


def event_defs(files):
    for path, b in files.items():
        if not path.startswith("events/") or not path.endswith(".txt"):
            continue
        src = decode(b)
        for node in parse(src):
            if node.key in EVENT and isinstance(node.value, list):
                event_id = atom(val(node.value, "id"))
                if event_id:
                    yield event_id, path, src, node


def save(folder, name, header, rows):
    with (folder / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as h:
        w = csv.writer(h, delimiter=";", lineterminator="\n")
        w.writerow(header)
        w.writerows(sorted(rows))


def audit(game, out):
    if not (game / "events").is_dir():
        raise ValueError(f"No HOI4 events in {game}")
    if out == game or game in out.parents:
        raise ValueError("Choose an output path outside the installation")
    if re.search(
        r"(?m)^\s*replace_path\s*=",
        (ROOT / "descriptor.mod").read_text(encoding="utf-8-sig"),
    ):
        raise ValueError("Review replace_path before using exact-file comparison")
    out.mkdir(exist_ok=True, parents=True)
    original = dict(inventory(game))
    for path in sorted((game / "dlc").rglob("*.zip")):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.startswith(
                    ("events/", "common/", "history/")
                ) and name.endswith((".txt", ".lua")):
                    original[name] = archive.read(name)
    local = dict(inventory(ROOT))
    merged = original | local
    ids = {i: p for i, p, _, _ in event_defs(original)}
    refs = defaultdict(set)
    totals = Counter()
    hooks = []
    for name, b in merged.items():
        group = "/".join(
            name.split("/")[
                : 1 if name.startswith(("events/", "map/", "interface/")) else 2
            ]
        )
        if name in original:
            totals[group, "base"] += 1
        if name in local:
            totals[group, "replaced" if name in original else "added"] += 1
        if not name.startswith(("common/", "events/", "history/", "interface/")):
            continue
        src = decode(b)
        for m in REFERENCE.finditer(COMMENTS.sub("", src)):
            if m[1] in ids and name != ids[m[1]]:
                refs[m[1]].add(name)
        if name.startswith("common/on_actions/") and name.endswith(".txt"):
            for root in parse(src):
                if root.key != "on_actions":
                    continue
                for hook in root.value:
                    if not hook.key or not isinstance(hook.value, list):
                        continue
                    targets = sorted(
                        {
                            n.key
                            for n in walk(hook.value)
                            if n.key and re.fullmatch("[A-Z]{3}", n.key)
                        }
                    )
                    hooks.append(
                        [
                            name,
                            src.count("\n", 0, hook.begin) + 1,
                            hook.key,
                            "NW" if name in local else "V",
                            ",".join(targets),
                        ]
                    )
    rows = []
    seen = set()
    for eid, path, src, e in event_defs(merged):
        if eid not in ids:
            continue
        seen.add(eid)
        trigger = next((x for x in e.value if x.key == "trigger"), None)
        test = (
            COMMENTS.sub("", src[trigger.begin : trigger.end]).strip()
            if trigger
            else ""
        )
        mode = "call" if val(e.value, "is_triggered_only") == "yes" else "auto"
        if NEVER.fullmatch(test):
            mode = "off"
        rows.append(
            [
                eid,
                path,
                src.count("\n", 0, e.begin) + 1,
                "NW" if path in local else "V",
                mode,
                ",".join(sorted(refs[eid])),
            ]
        )
    for eid in set(ids) - seen:
        rows.append([eid, ids[eid], 0, "NW", "missing", ",".join(sorted(refs[eid]))])
    save(out, "events", ["id", "path", "line", "source", "mode", "outside_files"], rows)
    save(
        out,
        "layers",
        ["dir", "base", "replaced", "added"],
        [
            [d, *[totals[d, k] for k in ("base", "replaced", "added")]]
            for d in sorted({key[0] for key in totals})
        ],
    )
    save(out, "hooks", ["path", "line", "hook", "source", "scopes"], hooks)
    print(
        f"{len(original)} game files, {len(local.keys() & original.keys())} overrides, {len(ids)} event IDs, {len(hooks)} hooks"
    )
    print(Counter(r[4] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--game",
        type=Path,
        default=Path(
            os.environ.get(
                "HOI4_GAME_PATH",
                Path.home() / ".local/share/Steam/steamapps/common/Hearts of Iron IV",
            )
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="dedicated folder for events.csv, layers.csv and hooks.csv",
    )
    opts = parser.parse_args()
    audit(opts.game.resolve(), opts.out.resolve())
