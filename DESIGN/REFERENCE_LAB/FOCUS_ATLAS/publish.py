"""Static local reader. Shards only contain base64 compressed JSON, never executable game text."""

from build import DB, NAMES
from model import (
    PROJECTS,
    Path,
    json,
    sqlite3,
    writejs,
    defaultdict,
    num,
    unpack,
    short,
    pack,
)
import sys


def publish(p, db, folder):
    c = sqlite3.connect(db)
    info = json.loads(
        c.execute("select info from project where p=?", (p,)).fetchone()[0]
    )
    root = folder / "data"

    def write(stem, dat):
        writejs(root / p / (stem + ".js"), p + "/" + stem, dat)

    trees = []
    branches = defaultdict(list)
    places = defaultdict(list)
    for b, n, x, y, r, s, flags in c.execute(
        "select num,n,x,y,role,notes,tags from place where p=? order by num,n", (p,)
    ):
        places[b].append([n, num(x), num(y), r, s, flags])
        branches[n].append(b)
    for b, i, path, kind, nodes, j in c.execute(
        "select num,i,path,kind,nodes,info from tree where p=? order by kind,i", (p,)
    ):
        trees.append([b, i, kind, nodes, path])
        write("t" + str(b), [json.loads(j), places.pop(b, [])])
    del places
    look = defaultdict(list)
    for n, k, i in c.execute("select n,k,i from record where p=?", (p,)):
        look[k, i].append(n)
    flags = defaultdict(list)
    incoming = defaultdict(list)
    for n, target, sym, verb, phase, demo in c.execute(
        "select n,target,symbol,verb,phase,demo from edge where p=?", (p,)
    ):
        if target == "#":
            flags[sym].append([n, verb, phase, demo])
        else:
            for dest in look.get((target, sym), []):
                incoming[dest].append([n, verb, phase, demo])
    names = {}
    shards = defaultdict(dict)
    for idx, (key, ls) in enumerate(flags.items()):
        names[key] = idx // 300
        shards[idx // 300][key] = ls
    for q, part in shards.items():
        write("f" + str(q), part)
    del flags, shards, look
    idx = [None]
    bundle = {}

    def flush():
        if bundle:
            write("c" + str(next(iter(bundle)) // 240), bundle)
            bundle.clear()

    for n, k, i, head, path, a, b, blob, topics, desc in c.execute(
        """select r.n,r.k,r.i,r.head,r.path,r.a,r.b,r.detail,s.topics,s.explanation from record r left join study s on r.p=s.p and r.n=s.n where r.p=? order by r.n""",
        (p,),
    ):
        if n % 240 == 0:
            flush()
        body, meta, code, links, t = unpack(blob)
        assert len(idx) == n
        idx.append(
            [
                k,
                i,
                short(head, 110),
                branches.get(n, []),
                topics or "",
                meta.get("days"),
                meta.get("req", []),
                meta.get("ex", []),
            ]
        )
        bundle[n] = [
            path,
            a,
            b,
            head,
            body,
            meta,
            code,
            links,
            t,
            incoming.pop(n, []),
            desc or "",
        ]
    flush()
    write(
        "index",
        [
            idx,
            trees,
            names,
            {
                k: info[k]
                for k in (
                    "days",
                    "topics",
                    "hash",
                    "replaced",
                    "count",
                    "github",
                    "base",
                )
            },
        ],
    )
    print(p, len(idx) - 1, len(trees), flush=True)
    return [p, NAMES[p], info["count"]["F"]]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    project = [publish(p, folder / DB, folder) for p in (sys.argv[2:] or PROJECTS)]
    if len(project) == len(PROJECTS):
        (folder / "index.html").write_text(
            Path(__file__)
            .with_name("viewer.html")
            .read_text()
            .replace("__CATALOG__", pack(project))
        )
