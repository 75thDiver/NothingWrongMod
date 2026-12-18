"""Verify or show a complete sequence of annotated source ranges."""

import csv, hashlib
from survey import HERE, arguments, roots

INDEX = HERE / "routes.csv"


def extract(root, rel, x, y):
    p = (root / rel).resolve()
    if not p.is_relative_to(root.resolve()) or x < 1 or y < x:
        raise ValueError("Invalid range")
    lines = p.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    if y > len(lines):
        raise ValueError(f"{p} has {len(lines)} lines")
    body = "\n".join(lines[x - 1 : y])
    return body, hashlib.sha256(body.encode()).hexdigest()


def main():
    parser = arguments()
    parser.add_argument("route", nargs="?", help="a topic key or ALL")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    base = roots(args)
    ok = bad = 0
    with INDEX.open(encoding="utf-8-sig") as src:
        for row in csv.DictReader(src):
            name, project, rel, x, y, digest = row.values()
            if args.route not in (None, name, "ALL"):
                continue
            print(name, project, rel, x, y)
            if args.route is None:
                continue
            try:
                body, h = extract(base[project], rel, int(x), int(y))
                if h != digest:
                    raise ValueError("Source changed, recheck by ID")
            except (OSError, ValueError) as err:
                print(err)
                bad += 1
                continue
            ok += 1
            if args.show:
                print(body)
    if args.route:
        print(f"{ok} verified, {bad} missing or changed")
        if not ok or bad:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
