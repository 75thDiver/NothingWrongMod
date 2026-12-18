"""Read verified excerpts from a named route in sources.csv, never write to mods."""

import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from atlas import STEAM, IDS, textof


@lru_cache(maxsize=3)
def read(path):
    return textof(path.read_bytes()).splitlines()


def excerpt(path, start, end):
    lines = read(path)
    if not 1 <= start <= end <= len(lines):
        raise ValueError(f"Bad range {path}:{start}-{end}")
    return "\n".join(lines[start - 1 : end])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "route", nargs="?", help="route name, or ALL to verify all routes"
    )
    parser.add_argument("--game", type=Path, default=STEAM / "common/Hearts of Iron IV")
    parser.add_argument(
        "--workshop", type=Path, default=STEAM / "workshop/content/394360"
    )
    parser.add_argument("--md", type=Path)
    parser.add_argument(
        "--show",
        action="store_true",
        help="print source lines after checking their hashes",
    )
    args = parser.parse_args()
    roots = {"V": args.game, **{k: args.workshop / str(i) for k, i in IDS.items()}}
    if args.md:
        roots["MD"] = args.md
    errors = checked = 0
    with Path(__file__).with_name("sources.csv").open(encoding="utf-8-sig") as file:
        for route, key, name, a, b, digest, note in csv.reader(list(file)[1:]):
            if not args.route:
                print(route, key, note)
                continue
            if args.route not in (route, "ALL"):
                continue
            print(f"[{key}] {name}:{a}-{b}  {note}")
            root = roots.get(key)
            if not root or not (root / name).resolve().is_relative_to(root.resolve()):
                print("Missing source or invalid path. Supply --md DIR for MD.")
                errors += 1
                continue
            try:
                code = excerpt(root / name, int(a), int(b))
            except (OSError, ValueError) as err:
                print(err)
                errors += 1
                continue
            if sha256(code.encode()).hexdigest() != digest:
                print("Changed since snapshot. Locate by ID again.")
                errors += 1
                continue
            checked += 1
            if args.show:
                print(code)
    if args.route:
        print(f"{checked} verified, {errors} unavailable/changed")
        if errors or not checked:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
