"""Compare directories that are available in both delivery channels."""

from pathlib import Path
from survey import roots, arguments
from review import save


def content(path):
    return path.read_bytes().replace(b"\r\n", b"\n").removeprefix(b"\xef\xbb\xbf")


def manifest(root, area):
    return {
        f.relative_to(root)
        for f in (root / area).rglob("*")
        if f.is_file()
        and not f.is_symlink()
        and f.suffix.lower() in {".txt", ".gfx", ".gui", ".lua", ".asset"}
    }


def main():
    parser = arguments()
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    base = roots(a)
    report = []
    for local, repo in [("KR", "KRG"), ("CWIC", "CWG"), ("OWB", "OWG")]:
        for area in ["common", "history", "events", "interface"]:
            left, right = base[local], base[repo]
            if not all((root / area).exists() for root in (left, right)):
                parser.error(f"Missing files for {repo} {area}")
            old, new = manifest(left, area), manifest(right, area)
            same = sum(content(left / p) == content(right / p) for p in old & new)
            report.append(
                [
                    local,
                    repo,
                    area,
                    same,
                    len(old & new) - same,
                    len(old - new),
                    len(new - old),
                ]
            )
    a.out.mkdir(parents=True, exist_ok=True)
    save(
        a.out / "channels.csv",
        "local repo area same changed workshop_only git_only",
        report,
    )


if __name__ == "__main__":
    main()
