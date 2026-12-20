"""Independent static checks against the source installations and the two exports."""

import hashlib, re, collections, json, sqlite3, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from readers import decode, PROJECTS
from model import unpack
from build import DB


def verify(folder):
    c = sqlite3.connect((folder / DB).resolve().as_uri() + "?mode=ro", uri=True)
    assert c.execute("pragma quick_check").fetchall() == [("ok",)]
    assert set(PROJECTS) == {p for p, in c.execute("select p from project")}
    report = []
    for p, title, raw in c.execute("select p,title,info from project order by rowid"):
        cfg = json.loads(raw)
        root = Path(cfg["root"])
        counts = cfg["count"]
        allf = {}
        events = {}
        exceptions = []
        credits = 0
        named = 0
        for k, n, ident, path, a, b, h, blob in c.execute(
            "select k,n,i,path,a,b,head,detail from record where p=? and k in ('F','E')",
            (p,),
        ):
            target = allf if k == "F" else events
            body, meta, src, links, t = unpack(blob)
            target.setdefault(path, []).append((a, b, n, ident, src))
            if k == "F":
                assert "\x00" not in ident and ident
                if h:
                    named += 1
        for path, kind, sha, err in c.execute(
            "select path,kind,sha,errors from sources where p=?", (p,)
        ):
            b = (root / path).read_bytes()
            assert hashlib.sha256(b).hexdigest() == sha, (p, path, "source changed")
            if kind not in ("F", "E"):
                continue
            s = decode(b)
            lines = s.split("\n")
            if err != "[]":
                exceptions.append([path, err])
            found = collections.Counter()
            for first, last, n, ident, raw in (allf if kind == "F" else events).get(
                path, []
            ):
                assert raw in (
                    "\n".join(lines[first - 1 : last])
                    + ("\n" if last < len(lines) else "")
                ), (p, path, first, last, n)
                found[first] += 1
            if kind == "F":
                masked = re.sub(
                    r'"(?:[^"\\\n]|\\.)*"|#[^\n]*', lambda m: " " * (len(m[0])), s
                )
                # Match the word focus only outside longer identifiers, preserving line numbers.
                for ln, line in enumerate(masked.split("\n"), 1):
                    for m in re.finditer(
                        r"(?<![\w.])(focus|shared_focus|joint_focus)\s*=\s*\{", line
                    ):
                        if found[ln]:
                            found[ln] -= 1
                            continue
                        before = "\n".join(lines[max(0, ln - 12) : ln])
                        text = "\n".join(lines[ln - 1 : ln + 150])
                        inside = text[m.start() :].split("{", 1)[-1].split("}", 1)[0]
                        if (
                            "=" not in re.sub(r"#[^\n]*", "", inside)
                            and "reduce_focus_completion_cost" in before
                        ):
                            credits += 1
                        else:
                            raise AssertionError(
                                (p, path, ln, "Check source", inside[:94])
                            )
        total = sum(map(len, allf.values()))
        assert (
            total
            == counts["F"]
            == c.execute(
                "select count(*) from study where p=? and length(explanation)>0", (p,)
            ).fetchone()[0]
        )
        assert (
            total
            == c.execute(
                "select count(distinct n) from place where p=? and n>0", (p,)
            ).fetchone()[0]
        )
        assert sum(map(len, events.values())) == counts["E"]
        assert c.execute("select count(*) from record where p=?", (p,)).fetchone()[
            0
        ] == sum(v for k, v in counts.items() if len(k) == 1)
        o = dict(
            p=p,
            title=title,
            days=cfg["days"],
            brace=exceptions,
            discounts=credits,
            named=named,
            **counts
        )
        del allf, events
        report.append(o)
        print(p, total, credits, exceptions, flush=True)
    counts = {(p, num): n for p, num, n in c.execute("select p,num,nodes from tree")}
    with zipfile.ZipFile(folder / "trees-xml.zip") as z:
        for item in z.namelist():
            tree = ET.fromstring(z.read(item))
            p = tree.get("project")
            b = int(item.split("/")[1].split("_")[0])
            assert counts.pop((p, b)) == len(tree.findall("focus")), item
            for f in tree.iter("focus"):
                assert f.get("id") and f.get("line")
    assert not counts
    (folder / "coverage.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    )
    print("XML and source ranges verified")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
