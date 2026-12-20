"""Read the reference database in read-only mode. Resolve original blocks from the snapshot."""

import argparse, sqlite3, os, json
from pathlib import Path
from model import keyof, unpack, enabled, flat, uniq
from build import DB


def locate(s=None):
    if s or os.getenv("NW_FOCUS_ATLAS"):
        return Path(s or os.environ["NW_FOCUS_ATLAS"])
    local = Path(__file__).with_name(DB)
    if local.is_file():
        return local
    paths = list(
        (Path.home() / ".codex/visualizations").glob("**/focus-atlas/library/" + DB)
    )
    if not paths:
        raise SystemExit("Укажите --db или NW_FOCUS_ATLAS. Инструкция в README.md.")
    return max(paths, key=lambda p: p.stat().st_mtime)


def connect(s=None):
    return sqlite3.connect(locate(s).resolve().as_uri() + "?mode=ro", uri=True)


def targets(c, p, k, i):
    rows = c.execute(
        "select p,n from record where p=? and k=? and i=?", (p, k, i)
    ).fetchall()
    if rows or p == "V":
        return rows
    info = json.loads(
        c.execute("select info from project where p=?", (p,)).fetchone()[0]
    )
    pref = {
        "F": "common/national_focus",
        "S": "common/scripted_effects",
        "D": "common/decisions",
        "E": "events",
        "T": "common/scripted_triggers",
        "I": "common/ideas",
        "B": "common/national_focus",
    }.get(k)
    if not pref or pref in info["replaced"]:
        return []
    return [
        (t, j)
        for t, j, path in c.execute(
            "select p,n,path from record where p=? and k=? and i=?",
            (info["base"], k, i),
        )
        if not c.execute(
            "select 1 from sources where p=? and path=?", (p, path)
        ).fetchone()
    ]


def show(c, p, n, code, reverse, d, seen, limit, tree=None):
    if (p, n) in seen or len(seen) >= limit:
        return
    seen.add((p, n))
    row = c.execute(
        "select k,i,head,path,a,b,detail from record where p=? and n=?", (p, n)
    ).fetchone()
    if not row:
        return
    k, i, head, path, a, b, data = row
    body, m, raw, ls, t = unpack(data)
    print("\n##", p, k, i, "·", head or "—", f"[{n}]")
    print(path + ":" + str(a) + "–" + str(b))
    if body:
        print(body)
    if k == "F":
        cost, topics, explanation = c.execute(
            "select days,topics,explanation from study where p=? and n=?", (p, n)
        ).fetchone()
        print(
            "cost",
            m["cost"] or "—",
            "· расчёт",
            cost if cost is not None else "—",
            "дн. ·",
            topics,
        )
        print(
            "Вход",
            " + ".join("(" + " / ".join(g) + ")" for g in m["req"]) or "—",
            "· исключения",
            ", ".join(m["ex"]) or "—",
        )
        print("Опора", m["rel"] or "—", "· Δ", m["x"], m["y"], "· сдвиги", m["off"])
        print(explanation)
        for num, name, x, y, r, note, tags in c.execute(
            "select t.num,t.i,q.x,q.y,q.role,q.notes,q.tags from place q join tree t using(p,num) where q.p=? and q.n=?",
            (p, n),
        ):
            if tree and tree != name:
                continue
            print(name, "·", x, y, "·", r, "·", tags)
            print(note)
            print(
                "  Дальше",
                ", ".join(
                    id_
                    for id_, data in c.execute(
                        "select r.i,r.detail from place q join record r on r.p=q.p and r.n=q.n where q.p=? and q.num=?",
                        (p, num),
                    )
                    if i in flat(unpack(data)[1]["req"])
                )
                or "—",
            )
    if k == "E":
        for j, (key, label) in enumerate(m.get("opts", []), 1):
            print(" ", j, key, label)
    if reverse:
        for a1, a2, a3, a4, ph, demo in c.execute(
            "select r.k,r.i,r.a,e.verb,e.phase,e.demo from edge e join record r using(p,n) where e.p=? and e.target=? and e.symbol=?",
            (p, k, i),
        ):
            print(" ←", a1, a2, a3, a4, ph, "(показ)" if demo else "")
    follow = []
    for l in ls:
        cmd, v, ph, scope, more, demo, topic = l
        demo = demo or cmd.endswith("tooltip")
        print(" ·", ph, scope, "[показ]" if demo else "", cmd, v, more)
        q = keyof(cmd, v)
        if not q:
            continue
        if reverse and q[0] == "#":
            for caller, other, part in c.execute(
                "select distinct r.i,e.verb,e.phase from edge e join record r using(p,n) where e.p=? and e.target='#' and e.symbol=? and r.n<>? and demo=0 limit 30",
                (p, q[1], n),
            ):
                print("    ↔", caller, part, other)
        if (
            d
            and q[0] in ("E", "S", "T", "D", "B")
            and not demo
            and (enabled(l) or q[0] == "T")
        ):
            follow += targets(c, p, *q)
    if code:
        print("\n```pdx\n" + raw + "\n```")
    for src, j in uniq(follow):
        show(c, src, j, code, False, d - 1, seen, limit)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("p", nargs="?")
    a.add_argument("id", nargs="?")
    for key in ("db", "kind", "topic", "tree", "role", "search"):
        a.add_argument("--" + key)
    a.add_argument("--depth", type=int, default=0)
    a.add_argument("--limit", type=int, default=15)
    for key in ("code", "reverse"):
        a.add_argument("--" + key, action="store_true")
    o = a.parse_args()
    c = connect(o.db)
    if not o.p:
        for p, t, info in c.execute("select p,title,info from project order by rowid"):
            g = json.loads(info)
            print(p, t, g["count"]["F"], g["count"]["E"], g["hash"][:12])
        return
    for p in o.p.split(","):
        if o.id:
            rows = c.execute(
                "select n from record where p=? and i=? and (? is null or k=?)",
                (p, o.id, o.kind, o.kind),
            ).fetchall()
            if not rows:
                print(p, o.id, "· в источнике не найдено")
            for (n,) in rows:
                show(
                    c, p, n, o.code, o.reverse, max(o.depth, 0), set(), o.limit, o.tree
                )
        else:
            if o.kind and o.kind != "F":
                for r in c.execute(
                    "select i,substr(head,1,65),path,a from record where p=? and k=? and (i like ? or head like ?) limit ?",
                    (
                        p,
                        o.kind,
                        "%" + (o.search or "") + "%",
                        "%" + (o.search or "") + "%",
                        o.limit,
                    ),
                ):
                    print(p, *r)
            else:
                args = [p]
                q = "select t.i,r.i,s.days,q.role,r.head from place q join tree t using(p,num) join study s on s.p=q.p and s.n=q.n join record r on r.p=q.p and r.n=q.n where q.p=?"
                if o.tree:
                    q += " and t.i=?"
                    args.append(o.tree)
                for field, v in [("s.topics", o.topic), ("q.role", o.role)]:
                    if v:
                        q += " and ('|'||" + field + "||'|') like ?"
                        args.append("%|" + v + "|%")
                if o.search:
                    q += " and (r.i like ? or r.head like ?)"
                    args += ["%" + o.search + "%"] * 2
                for row in c.execute(q + " limit ?", args + [o.limit]):
                    print(p, *row)


if __name__ == "__main__":
    main()
