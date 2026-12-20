"""Write a local design sketch, not an importable focus file."""

from lookup import connect, unpack
from model import distances, flat, uniq
from collections import defaultdict
import argparse


def sketch(c, p, fid, depth, tree=None):
    ids = c.execute(
        """select t.num,t.i,q.n from place q join tree t using(p,num)
 join study s on s.p=q.p and s.n=q.n where s.p=? and s.i=? order by t.num""",
        (p, fid),
    ).fetchall()
    matches = [x for x in ids if not tree or x[1] == tree]
    if not matches:
        raise ValueError((p, fid, "Проверьте источник и название древа"))
    b, name, root = matches[0]
    if len(matches) > 1:
        print("Выбран первый из вариантов", ", ".join(i[1] for i in matches))
    print("##", p, name, "·", fid)
    rows = {}
    keys = {}
    adj = defaultdict(list)
    children = defaultdict(list)
    src = c.execute(
        "select json_extract(info,'$.base') from project where p=?", (p,)
    ).fetchone()[0]
    for n, x, y, role, flag in c.execute(
        "select n,x,y,role,tags from place where p=? and num=?", (p, b)
    ):
        i, head, detail = c.execute(
            "select i,head,detail from record where p=? and n=?",
            (p if n > 0 else src, abs(n)),
        ).fetchone()
        _, meta, _, links, _ = unpack(detail)
        rows[n] = (i, head, x, y, role, flag, meta, links)
        keys[i] = n
    for n, (*_, m, ls) in rows.items():
        for i in flat(m["req"]):
            if i in keys:
                a = keys[i]
                adj[a].append(n)
                adj[n].append(a)
                children[a].append(n)
    used = [n for n, d in distances(root, adj).items() if d <= depth]
    used.sort(key=lambda n: (rows[n][3] is None, rows[n][3], rows[n][2] or 0, n))
    names = {rows[n][0]: "N" + str(j + 1) for j, n in enumerate(used)}
    label = lambda i: names.get(i, "внешний " + i)
    print(
        "Обозначения действуют только внутри схемы. Слева от стрелки указаны условия."
    )
    for n in used:
        i, head, x, y, role, flags, m, ls = rows[n]
        parents = (
            " + ".join("(" + " или ".join(map(label, g)) + ")" for g in m["req"])
            or "начало"
        )
        exclusions = " / ".join(map(label, m["ex"]))
        print(
            "\n" + parents + " → " + label(i),
            head or i,
            "·",
            role,
            "·",
            m["days"],
            "дн. · X",
            x,
            "Y",
            y,
        )
        print(
            "  ",
            i,
            "· опора",
            label(m["rel"]) if m["rel"] else "—",
            "· исключения",
            exclusions or "—",
            flags,
        )
        if m["off"]:
            print("   Условные сдвиги", m["off"])
        for k, v, ph, path, more, demo, topic in ls:
            if k in (
                "event",
                "S",
                "T",
                "load_focus_tree",
                "complete_national_focus",
                "has_country_flag",
            ) or topic in (
                "союз",
                "война",
                "повод",
                "зависимость",
                "договор",
                "срок",
                "земли",
                "мир",
            ):
                print("   ", ("[показ] " if demo else ""), ph, path, k, v, more)
    print("\nПроверить перед переносом")
    print("  Сколько направлений выходят из узла —", len(set(children[root])))
    print(
        "  Внешних предшественников в этом фрагменте —",
        len(set(a for n in used for a in flat(rows[n][6]["req"]) if a not in names)),
    )
    print(
        "  Для каких направлений ответ, пропуск или смена власти меняют состав следующего ряда?"
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("example", nargs="+", help="Источник/ID, например V/GER_anschluss")
    a.add_argument("--tree")
    a.add_argument("--depth", type=int, default=1)
    a.add_argument("--db")
    o = a.parse_args()
    c = connect(o.db)
    for arg in o.example:
        sketch(c, *arg.split("/", 1), o.depth, o.tree)
