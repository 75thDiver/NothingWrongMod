"""Coverage against local Git trees, and collisions between optional translations."""

from itertools import combinations
from pathlib import Path
import re, subprocess
from survey import REPOS, roots, arguments
from review import save


def git(root, *args):
    return (
        subprocess.check_output(["git", "-C", str(root), *args]).decode().rstrip("\n")
    )


def repositories(base):
    for k in REPOS:
        root = base[k]
        head = git(root, "rev-parse", "HEAD")
        listing = git(
            root, "ls-tree", "--full-tree", "-r", "--name-only", "-z", "HEAD"
        ).split("\0")
        active = git(root, "rev-parse", "--show-prefix")
        files = [p[len(active) :] for p in listing if p and p.startswith(active)]
        logic = [
            p
            for p in files
            if p.split("/")[0] in ("common", "history", "events", "interface")
            and Path(p).suffix.lower() in {".txt", ".asset", ".lua", ".gui", ".gfx"}
        ]
        yield k, head, len(listing) - 1, len(files), len(logic), sum(
            (root / p).is_file() for p in logic
        )


def translations(base):
    keys = {}
    for k in ["RU1", "RU2", "RU3"]:
        keys[k] = {}
        for p in sorted(base[k].rglob("*.yml")):
            for m in re.finditer(
                r'^\s*([^\s#:]+):\d*\s*"([^\n]*)"\s*$',
                p.read_text(encoding="utf-8-sig", errors="replace"),
                re.M,
            ):
                keys[k][m[1]] = m[2]
    for a, b in combinations(keys, 2):
        both = keys[a].keys() & keys[b].keys()
        yield a, b, len(keys[a]), len(keys[b]), len(both), sum(
            keys[a][k] != keys[b][k] for k in both
        )


if __name__ == "__main__":
    parser = arguments()
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    base = roots(a)
    a.out.mkdir(exist_ok=True, parents=True)
    save(
        a.out / "revisions.csv",
        "repo head full_tree game_subtree logic_paths present",
        repositories(base),
    )
    save(
        a.out / "translations.csv",
        "a b keys_a keys_b shared different_text",
        translations(base),
    )
