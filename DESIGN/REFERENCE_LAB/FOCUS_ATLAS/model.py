"""Topology in a particular tree. Distinguish prerequisites, drawing anchors and event switches."""

from collections import defaultdict, Counter, deque
from pathlib import Path
import re, json, sqlite3, gzip, base64, itertools, math
from readers import PROJECTS, GIT, CLASS, pack

FOREIGN = {
    "союз",
    "разрыв",
    "война",
    "повод",
    "зависимость",
    "земли",
    "претензии",
    "мир",
    "договор",
}
STAGES = {
    "completion_reward",
    "select_effect",
    "completion_reward_joint_originator",
    "completion_reward_joint_member",
}


def uniq(xs):
    return list(dict.fromkeys(xs))


def num(x):
    try:
        f = float(x)
        if not math.isfinite(f):
            return None
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return None


def days(v, scale):
    n = num(v)
    if n is not None:
        return num(round(n * scale, 3))


def short(t, n=58):
    t = " ".join(re.sub("§.", "", t).replace("\\n", " ").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def flat(seq):
    return list(itertools.chain.from_iterable(seq))


def keyof(k, v):
    if k in ("S", "T"):
        return k, v
    if k == "event":
        return "E", v
    if k in ("has_focus_tree", "load_focus_tree"):
        return "B", v
    if k in (
        "reduce_focus_completion_cost",
        "complete_national_focus",
        "uncomplete_national_focus",
        "has_completed_focus",
        "is_focus_available",
        "has_active_focus",
        "focus_progress",
    ):
        return "F", v
    if k in (
        "activate_mission",
        "activate_decision",
        "activate_targeted_decision",
        "has_completed_decision",
        "has_active_mission",
        "has_active_decision",
        "remove_mission",
        "remove_decision",
        "unlock_decision_tooltip",
    ):
        return "D", v
    if k in (
        "add_ideas",
        "remove_ideas",
        "add_idea",
        "remove_idea",
        "has_idea",
        "add_timed_idea",
    ):
        return "I", v
    if k in ("has_dynamic_modifier", "add_dynamic_modifier", "remove_dynamic_modifier"):
        return "M", v
    if k.endswith(("_country_flag", "_global_flag", "_state_flag", "_character_flag")):
        return "#", k.split("_", 1)[-1] + ":" + v
    return None


def enabled(l):
    k, v, ph, path, more, demo, cls = l
    return not demo and not any(
        x in path.split("/")
        for x in (
            "limit",
            "trigger",
            "ai_chance",
            "ai_will_do",
            "modifier",
            "available",
            "allow_branch",
            "bypass",
            "allowed",
            "visible",
            "custom_trigger_tooltip",
            "potential",
        )
    )


def zipdata(data):
    return gzip.compress(pack(data).encode(), compresslevel=2, mtime=0)


def unpack(b):
    return json.loads(gzip.decompress(b))


def writejs(f, key, data):
    f.parent.mkdir(exist_ok=True, parents=True)
    f.write_text(
        "register("
        + pack(key)
        + ',"'
        + base64.b64encode(zipdata(data)).decode()
        + '");\n'
    )


def trees(source, extra=()):
    # A shared entry imports its shared descendants. References to another root as a prerequisite do not import that root.
    shared = defaultdict(list)
    memb = defaultdict(list)
    children = defaultdict(list)
    declared = set()
    for j, x in source.items():
        if x["kind"] in {"shared_focus", "joint_focus"}:
            shared[x["i"]].append(j)
            for parent in flat(x["req"]):
                children[parent].append(j)
        if x["t"]:
            memb[(x["t"], x["path"])].append(j)
    for tree in extra:
        j, i, path, meta = tree
        direct = memb.get((i, path), [])
        members = dict.fromkeys(direct)
        unresolved = []
        todo = deque(meta["shared"])
        seen = set()
        while todo:
            k = todo.popleft()
            if k in seen:
                continue
            seen.add(k)
            if k not in shared:
                unresolved.append(k)
            for n in shared.get(k, []):
                members[n] = None
                for m in children.get(k, []):
                    todo.append(source[m]["i"])
        declared.update(members)
        yield j, i, path, meta["kind"], list(members), unresolved
    missing = defaultdict(list)
    for n, x in source.items():
        if n not in declared and not x.get("foreign"):
            missing[x["path"]].append(n)
    for no, (path, members) in enumerate(missing.items(), 1):
        yield -no, "∅ " + Path(path).stem, path, "loose", members, []


def positions(items):
    byid = defaultdict(list)
    for n, x in items.items():
        byid[x["i"]].append(n)
    unique = {i: a[0] for i, a in byid.items() if len(a) == 1}
    xy = {}

    def go(n, stack):
        if n in xy:
            return xy[n]
        x = items[n]
        ref = x["rel"]
        dx, dy = num(x["x"] or 0), num(x["y"] or 0)
        if n in stack:
            return (None, None, "цикл координат")
        if dx is None or dy is None:
            return (None, None, "нет числовой пары")
        if ref and ref not in unique:
            return (None, None, "нет единственной опоры " + ref)
        a, b, s = go(unique[ref], stack | {n}) if ref else (0, 0, "")
        xy[n] = (a + dx, b + dy, "") if not s else (None, None, s)
        return xy[n]

    for n in items:
        xy[n] = go(n, set())
    return unique, xy


def distances(seed, adj):
    todo = deque([(seed, 0)])
    d = {}
    while todo:
        n, k = todo.popleft()
        if n not in d:
            d[n] = k
            for v in adj.get(n, []):
                todo.append((v, k + 1))
    return d


def analyse(nodes, mode):
    ids, xy = positions(nodes)
    kids = defaultdict(list)
    parents = {}
    missing = {}
    revex = defaultdict(set)
    for n, x in nodes.items():
        need = uniq(flat(x["req"]))
        missing[n] = [a for a in need if a not in ids]
        parents[n] = [ids[a] for a in need if a in ids]
        for a in parents[n]:
            kids[a].append(n)
        for a in x["ex"]:
            if a in ids:
                revex[ids[a]].add(n)
    buckets = Counter(v[:2] for v in xy.values() if not v[2])
    for seq, (n, o) in enumerate(nodes.items()):
        x, y, err = xy[n]
        ch = kids[n]
        par = parents[n]
        req = o["req"]
        flags = []
        roles = []
        notes = []

        def name(a):
            return short(nodes[a]["head"] or nodes[a]["i"], 46)

        def pair(a):
            return "«" + name(a) + "»"

        if mode == "continuous_focus_palette":
            roles = ["постоянный"]
            notes = ["Действует, пока выбран. Позиция в перечне условна."]
            x, y, err = seq % 5 * 3, seq // 5, ""
        else:
            if not req:
                roles.append("вход")
            if o.get("empty"):
                flags.append("пустое условие")
            if len(req) > 1:
                roles.append("сборка")
            if any(len(g) > 1 for g in req):
                roles.append("обходной вход")
            if len(ch) > 1:
                roles.append("развилка")
            if not ch:
                roles.append("конец линии")
            if o["ex"] or revex[n]:
                roles.append("выбор")
            if o.get("delta"):
                notes.append(o["delta"])
            if not roles:
                roles = ["продолжение"]
            if len(req) > 1 or any(len(g) > 1 for g in req):
                notes.append(
                    "Нужны все группы ("
                    + ") и (".join(
                        " или ".join(pair(ids[a]) if a in ids else a for a in g)
                        for g in req
                    )
                    + ")."
                    if len(req) > 1
                    else "Достаточно одного входа из " + str(len(req[0])) + "."
                )
            if len(ch) > 1:
                rival = [
                    (a, b)
                    for a, b in itertools.combinations(ch, 2)
                    if a in revex[b] or b in revex[a]
                ]
                notes.append(
                    "Из "
                    + str(len(ch))
                    + " продолжений "
                    + (
                        "есть прямой выбор между "
                        + pair(rival[0][0])
                        + " и "
                        + pair(rival[0][1])
                        + "."
                        if rival
                        else "ни одна пара не запрещает друг друга напрямую."
                    )
                )
                d = [distances(a, kids) for a in ch]
                same = set(d[0]).intersection(*d[1:]) - {n}
                if same:
                    join = min(
                        same,
                        key=lambda a: (max(z[a] for z in d), sum(z[a] for z in d), a),
                    )
                    notes.append(
                        "Ближайшее общее продолжение — "
                        + pair(join)
                        + " (расстояния "
                        + ", ".join(str(z[join] + 1) for z in d)
                        + ")."
                    )
                    flags.append("сходятся")
                else:
                    notes.append("Общего потомка по линиям требований нет.")
            if o["ex"]:
                opp = [a for a in o["ex"] if a in ids]
                if opp:
                    notes.append(
                        "Закрывает "
                        + ", ".join(pair(ids[a]) for a in opp[:3])
                        + (" и другие варианты." if len(opp) > 3 else ".")
                    )
            if revex[n] - set(ids[a] for a in o["ex"] if a in ids):
                flags.append("односторонний запрет")
            if o["rel"] and o["rel"] not in flat(req):
                flags.append("иная опора")
                if o["rel"] in ids:
                    notes.append(
                        "Координаты отсчитаны от "
                        + pair(ids[o["rel"]])
                        + ". Этой связи в требованиях нет."
                    )
            if err:
                flags.append(err)
            if o["x"] == "" or o["y"] == "":
                flags.append("ноль по умолчанию")
            if not err and buckets[(x, y)] > 1:
                flags.append("одно место до сдвигов")
            if o["off"]:
                flags.append("условный сдвиг")
            if missing[n]:
                flags.append("внешний или неоднозначный вход")
            if not err:
                if len(par) == 1 and not xy[par[0]][2]:
                    a, b, _ = xy[par[0]]
                    dx, dy = x - a, y - b
                    if dy <= 0:
                        flags.append("проверить направление")
                    if not dx:
                        notes.append(
                            "На оси "
                            + pair(par[0])
                            + ", разница рядов "
                            + str(dy)
                            + "."
                        )
                    elif len(kids[par[0]]) > 1:
                        notes.append(
                            "От "
                            + pair(par[0])
                            + " отступ "
                            + str(abs(dx))
                            + (" вправо." if dx > 0 else " влево.")
                        )
                    else:
                        notes.append(
                            "Линия от "
                            + pair(par[0])
                            + " смещена по X на "
                            + str(dx)
                            + "."
                        )
                for ns, what in ((par, "входов"), (ch, "продолжений")):
                    if len(ns) > 1 and all(not xy[a][2] for a in ns):
                        xx = [xy[a][0] for a in ns]
                        delta = num(x - (min(xx) + max(xx)) / 2)
                        notes.append(
                            ("На середине размаха " + what + ".")
                            if not delta
                            else (
                                "Сдвиг от середины "
                                + what
                                + " по X равен "
                                + str(delta)
                                + "."
                            )
                        )
                if len(par) == 0 and len(ch) == 1:
                    notes.append("Начинает линию к " + pair(ch[0]) + ".")
            if not ch and "конец линии" in roles and o.get("remotes"):
                notes.append("У линии есть продолжение за пределами графа фокусов.")
        yield n, dict(
            x=x,
            y=y,
            roles=roles,
            children=ch,
            parents=par,
            missing=missing[n],
            flags=flags,
            notes=" ".join(notes),
        )
