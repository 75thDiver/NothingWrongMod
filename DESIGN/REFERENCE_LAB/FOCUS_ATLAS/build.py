"""Build the portable local study, without modifying original scripts."""

from model import (
    PROJECTS,
    GIT,
    CLASS,
    pack,
    uniq,
    flat,
    short,
    days,
    trees,
    analyse,
    enabled,
    unpack,
    zipdata,
    keyof,
    FOREIGN,
    STAGES,
    Counter,
    deque,
    defaultdict,
    json,
    Path,
    sqlite3,
    re,
)
from readers import digest, parse, BASE
import readers
import sys, zipfile, xml.etree.ElementTree as ET

NAMES = {
    "V": "Hearts of Iron IV",
    "KRG": "Kaiserreich · GitHub",
    "KX": "Kaiserredux",
    "MD": "Millennium Dawn · GitHub",
    "RT56": "The Road to 56",
    "TGWR": "The Great War Redux",
    "AUS": "Austria Redone",
    "YUG": "Yugoslavia Overhaul Revived",
    "CZE": "Czechoslovakia Overhaul",
    "EAW": "Equestria at War",
    "OWB": "Old World Blues",
    "CWIC": "Cold War",
    "TFR": "The Fire Rises",
    "TNO": "The New Order",
}
NAMES.update(
    HUN="Expanded Hungary",
    RF="Red Flood",
    ALB="Albania Focus Tree Mod",
    ROM="Legacy of Romania",
    JAP="The Land of the Rising Sun",
    FRA="France Expanded",
    USA="United States Expanded",
    TGWX="The Great War Redux · Expanded",
    DBR="Der Bruderkrieg Redux",
)
DB = "focus-atlas.sqlite3"


def init(c):
    c.executescript(
        """pragma journal_mode=off;pragma synchronous=off;pragma temp_store=file;
 create table project(p text primary key, title text, info text);
 create table sources(p text,path text,kind text,sha text,errors text,primary key(p,path)) without rowid;
 create table record(p text,n int,k text,i text,head text,path text,a int,b int,detail blob,primary key(p,n)) without rowid;
 create table edge(p text,n int,target text,symbol text,verb text,phase text,demo int);
 create table tree(p text,num int,i text,path text,kind text,nodes int,info text,primary key(p,num)) without rowid;
 create table place(p text,num int,n int,x real,y real,role text,notes text,tags text,primary key(p,num,n)) without rowid;
 create table study(p text,n int,i text,days real,topics text,explanation text,primary key(p,n)) without rowid;
 """
    )


def export_xml(z, p, b, name, subset, computed, mode, missing):
    def tag(parent, kind, **k):
        return ET.SubElement(
            parent, kind, {key: str(v) for key, v in k.items() if v is not None}
        )

    a = ET.Element("tree", project=p, id=name, kind=mode)
    for v in missing:
        tag(a, "unresolved", id=v)
    for n, j in subset.items():
        g = computed[n]
        x = tag(
            a,
            "focus",
            id=j["i"],
            source=BASE.get(p, "V") if n < 0 else p,
            record=abs(n),
            x=g["x"],
            y=g["y"],
            dx=j["x"],
            dy=j["y"],
            anchor=j["rel"],
            cost=j["cost"],
            days=j["days"],
            path=j["path"],
            line=j["a"],
        )
        tag(x, "name").text = j["head"]
        for group in j["req"]:
            r = tag(x, "one-of")
            for k in group:
                tag(r, "ref", id=k)
        for k in j["ex"]:
            tag(x, "exclusive", id=k)
        for dx, dy in j["off"]:
            tag(x, "conditional-offset", dx=dx, dy=dy)
        tag(x, "observation").text = g["notes"]
        for v in j["links"]:
            k, i, ph, path, more, demo, topic = v
            if (
                k in ("S", "event", "load_focus_tree", "has_completed_focus", "T")
                or topic in FOREIGN
            ):
                tag(
                    x,
                    "link",
                    type=k,
                    id=i,
                    phase=ph,
                    scope=path,
                    preview=demo,
                    detail=more,
                )
    ET.indent(a)
    z.writestr(
        p + "/" + str(b) + "_" + re.sub(r"[^\w.-]", "_", name)[:120] + ".xml",
        re.sub(
            r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", ET.tostring(a, encoding="unicode")
        ).encode(),
    )


def stripcode(s):
    return re.sub(
        r'"(?:\\.|[^"\\\n])*"|#[^\n]*|\s+',
        lambda m: m[0] if m[0].startswith('"') else "",
        s,
    )


def diplomacy(code, kind, old, known):
    # Resolve template-based factions and two-way arrangements with their scope and phase.
    if not any(w in code for w in DIPLO) or kind == "B":
        return
    root = parse(code)[0]
    if len(root.c) != 1:
        return
    readers.ntext[0] = code
    for l in readers.links(root.c[0], known):
        if l[0] in DIPLO:
            old.append(l)


DIPLO = {
    "create_faction_from_template": "союз",
    "add_faction_goal": "цель союза",
    "remove_faction_goal": "цель союза",
    "diplomatic_relation": "договор",
    "end_puppet": "зависимость",
    "set_faction_leader": "союз",
    "set_faction_spymaster": "союз",
    "add_faction_member": "союз",
    "remove_from_war": "мир",
    "set_war_support": "внутри",
    "add_to_war_with": "война",
    "release_on_controlled": "земли",
    "annex_country_effect": "земли",
    "remove_wargoal": "снятие повода",
    "create_faction_leader": "союз",
    "remove_targeted_decision": "срок",
    "add_to_faction_effect": "союз",
    "force_peace": "мир",
    "set_state_controller_to": "земли",
    "give_military_access": "договор",
    "give_guarantee": "договор",
    "set_truce": "договор",
}
DIPLO = {k: v for k, v in DIPLO.items() if k not in CLASS}


def one(p, base, c, z, van, vaninfo):
    o = sqlite3.connect(base / (p + ".db"))
    cfg = json.loads(o.execute("select data from config").fetchone()[0])
    cfg["workshop"] = PROJECTS[p]
    cfg["github"] = GIT.get(p)
    cfg["base"] = BASE.get(p, "V")
    c.executemany(
        "insert into sources values(?,?,?,?,?)",
        (
            (p, path, kind, sha, err)
            for path, sha, kind, err in o.execute("select * from file")
        ),
    )
    treespec = []
    ff = {}
    graph = {}
    titles = {}
    ident = defaultdict(list)
    counts = Counter()
    paths = {r[0] for r in o.execute("select path from file where kind='F'")}
    for n, k, i in o.execute("select n,k,i from obj"):
        ident[k, i].append(n)
    unresolved = Counter()
    additions = {
        k: v
        for k, v in DIPLO.items()
        if ("S", k) not in ident and ("T", k) not in ident
    }
    CLASS.update(additions)

    def rows():
        for n, k, i, t, path, a, b, head, body, meta, code, links in o.execute(
            "select * from obj order by n"
        ):
            counts[k] += 1
            meta = json.loads(meta)
            links = json.loads(links)
            diplomacy(code, k, links, {})
            if k == "F" and "will_lead_to_war_with" in code:
                meta["warning"] = re.findall(
                    r"(?m)^\s*will_lead_to_war_with\s*=\s*(\w+)", code
                )
            if "reduce_focus_completion_cost" in code:
                for m in re.finditer(
                    r"reduce_focus_completion_cost\s*=\s*\{\s*focus\s*=\s*\{([^}]*)\}\s*cost\s*=\s*([^}\s]+)",
                    re.sub(r"#[^\n]*", "", code),
                ):
                    for fid in m[1].split():
                        links.append(
                            [
                                "reduce_focus_completion_cost",
                                fid,
                                "",
                                "",
                                m[2],
                                0,
                                "срок",
                            ]
                        )
            if k == "B":
                treespec.append((n, i, path, meta))
            if k in ("E", "S", "T", "D", "A", "G", "F", "B"):
                graph[n] = [
                    (k1, v, ph, scope, more, demo, topic)
                    for k1, v, ph, scope, more, demo, topic in links
                    if not demo
                    and (
                        topic in FOREIGN
                        or k1
                        in (
                            "S",
                            "event",
                            "activate_mission",
                            "activate_decision",
                            "activate_targeted_decision",
                            "load_focus_tree",
                            "complete_national_focus",
                        )
                    )
                ]
                if k == "E":
                    titles[i] = short(head, 65)
            if k == "F":
                variant = ""
                scale = cfg["days"]
                h = digest(stripcode(code).encode())
                if re.search(
                    r"(prerequisite|mutually_exclusive)\s*=\s*\{[^}]*\bOR\s*=", code
                ):
                    root = parse(code)[0].c[0]

                    def entries(block):
                        return (
                            block.vals("focus")
                            + block.vals("OR")
                            + flat(b.vals("focus") for b in block.fields("OR"))
                        )

                    meta["req"] = [entries(u) for u in root.fields("prerequisite")]
                    meta["ex"] = flat(
                        entries(u) for u in root.fields("mutually_exclusive")
                    )
                if [] in meta["req"]:
                    meta["empty"] = True
                    meta["req"] = [u for u in meta["req"] if u]
                if p == "V":
                    vaninfo[i] = h, head, body, meta
                elif i in vaninfo:
                    variant = (
                        "совпадает с V" if h == vaninfo[i][0] else "отличается от V"
                    )
                    if variant.startswith("отличается"):
                        v = vaninfo[i][3]
                        diff = []
                        for key, label in (
                            ("cost", "стоимость"),
                            ("rel", "опора"),
                            ("x", "шаг X"),
                            ("y", "шаг Y"),
                            ("req", "вход"),
                            ("ex", "запреты"),
                            ("off", "сдвиги"),
                            ("icon", "значок"),
                        ):
                            if v[key] != meta[key]:
                                diff.append(
                                    label
                                    + " "
                                    + short(str(v[key]), 65)
                                    + " → "
                                    + short(str(meta[key]), 65)
                                )
                        meta["delta"] = (
                            "Отличия от ванили по ID — " + ", ".join(diff) + "."
                            if diff
                            else "При тех же основных связях и координатах различается содержимое блока. Сверить условия и награду."
                        )
                    if "localisation" not in cfg["replaced"]:
                        if not head:
                            head = vaninfo[i][1]
                            meta["fallback"] = True
                        if not body:
                            body = vaninfo[i][2]
                            meta["fallbackBody"] = True
                meta.update(variant=variant, days=days(meta["cost"], scale))
                ff[n] = dict(
                    **meta,
                    i=i,
                    head=head,
                    path=path,
                    a=a,
                    t=t,
                    links=links,
                    remotes=bool(graph[n]),
                )
            if k == "B":
                meta["sourceTree"] = True
            if k == "E":
                labels = [q[0] for q in meta.get("opts", []) if q[0]]
                if len(labels) != len(set(labels)):
                    meta["repeat"] = True
            yield p, n, k, i, head, path, a, b, zipdata([body, meta, code, links, t])
            for v in links:
                d = keyof(v[0], v[1])
                if not d or not v[1]:
                    continue
                demo = int(bool(v[5] or v[0].endswith("tooltip")))
                if d[0] != "#" and d not in ident and not demo:
                    unresolved[d[0]] += 1
                yield p, n, *d, v[0], v[2], demo

    rbuf = []
    ebuf = []

    def flush():
        c.executemany("insert into record values(?,?,?,?,?,?,?,?,?)", rbuf)
        c.executemany("insert into edge values(?,?,?,?,?,?,?)", ebuf)
        rbuf.clear()
        ebuf.clear()

    for r in rows():
        if len(r) == 9:
            rbuf.append(r)
        else:
            ebuf.append(r)
        if len(rbuf) >= 1200:
            flush()
    flush()
    if p == "V":
        van.update(
            {
                -n: dict(x, foreign=True)
                for n, x in ff.items()
                if x["kind"] in ("shared_focus", "joint_focus")
            }
        )
    elif "common/national_focus" not in cfg["replaced"]:
        borrowed = van
        if p in BASE:
            borrowed = {}
            for n, i, path, a, title, blob in c.execute(
                "select n,i,path,a,head,detail from record where p=? and k='F'",
                (BASE[p],),
            ):
                _, m, _, ls, t = unpack(blob)
                if m["kind"] in ("shared_focus", "joint_focus"):
                    borrowed[-n] = dict(
                        **m,
                        i=i,
                        head=title,
                        path=path,
                        a=a,
                        t=t,
                        links=ls,
                        remotes=False,
                        foreign=True,
                    )
        for n, x in borrowed.items():
            if ("F", x["i"]) not in ident and x["path"] not in paths:
                ff[n] = x
    profiles = Counter()
    examples = {}

    # A trace through events/decisions proves a possible static path, never automatic execution.
    def trace(n):
        queue = deque([(n, 0, 0, "")])
        seen = set()
        found = {}
        limit = False
        while queue:
            j, h, e, via = queue.popleft()
            if (j, e) in seen:
                continue
            seen.add((j, e))
            for l in graph.get(j, ()):
                k, v, phase, scope, more, demo, topic = l
                if not enabled(l) or (j == n and phase not in STAGES):
                    continue
                if topic in FOREIGN:
                    dest = v if v else "по условию"
                    if dest in ("yes", "no") or k in (
                        "declare_war_on",
                        "create_wargoal",
                        "puppet",
                        "add_to_faction",
                        "set_autonomy",
                        "give_guarantee",
                    ):
                        if "target=" in more:
                            dest = more.split("target=", 1)[1].split(" ")[0]
                    tag = ("ответ" if e else "скрипт" if h else "фокус") + " · " + topic
                    found.setdefault(tag, [via, k, dest, phase, scope])
                elif k in (
                    "event",
                    "S",
                    "activate_mission",
                    "activate_decision",
                    "activate_targeted_decision",
                ):
                    typ = "S" if k == "S" else "E" if k == "event" else "D"
                    turns = e + int(typ != "S")
                    for dest in ident.get((typ, v), ()):
                        if (dest, turns) in seen:
                            continue
                        if h >= 6 or turns > 3 or len(seen) + len(queue) > 160:
                            limit = True
                            continue
                        queue.append(
                            (dest, h + 1, turns, (via + " → " if via else "") + v)
                        )
        return found, limit

    for n, x in ff.items():
        if n < 0:
            continue
        links = x["links"]
        topics = []
        notes = []
        fields = x["fields"]
        if x["variant"]:
            topics.append(x["variant"])
        if "allow_branch" in fields:
            topics.append("видимость")
        if any(
            k == "T" and ph in ("allow_branch", "available") for k, v, ph, *_ in links
        ):
            topics.append("особая проверка")
        if "bypass" in fields:
            topics.append("пропуск")
        if x["off"]:
            topics.append("сдвиг")
        if x.get("warning"):
            topics.append("предупреждение о войне")
        if "select_effect" in fields:
            topics.append("при выборе")
        if "on_uncomplete" in fields:
            topics.append("откат")
        if any(k == "has_dlc" for k, *_ in links):
            topics.append("DLC")
        locks = uniq(
            k + " " + v
            for k, v, ph, *_ in links
            if ph in ("allow_branch", "available", "enable")
            and (k == "T" or k.startswith("has_"))
        )
        if locks:
            if any("government" in l or "party" in l or "in_power" in l for l in locks):
                topics.append("власть")
            if any("_flag " in l for l in locks):
                topics.append("флаг")
            notes.append(
                "Условия входа проверяют "
                + ", ".join(locks[:3])
                + ("." if len(locks) <= 3 else " и др.")
            )
        if not x["cost"] and "continuous_focus" not in x["path"]:
            topics.append("нет cost")
        for stage, label in [
            ("select_effect", "При выборе"),
            ("completion_reward", "По завершении"),
            ("completion_reward_joint_member", "Для участника"),
            ("completion_reward_joint_originator", "Для инициатора"),
            ("on_uncomplete", "При отмене результата"),
        ]:
            calls = []
            actions = []
            for w in links:
                k, v, ph, scope, more, demo, cl = w
                if ph != stage or not enabled(w):
                    continue
                if k == "event":
                    topics.append("событие")
                    calls.append(
                        v
                        + (" «" + titles[v] + "»" if titles.get(v) else "")
                        + (" (" + more + ")" if more else "")
                    )
                elif k == "S":
                    topics.append("скрипт")
                    actions.append(v)
                elif cl:
                    topics.append(cl)
                    if cl != "счётчик":
                        actions.append(k + " " + v + (" " + more if more else ""))
            if calls:
                notes.append(
                    label + " возможен вызов " + ", ".join(uniq(calls)[:3]) + "."
                )
            if actions:
                notes.append(label + " в коде " + ", ".join(uniq(actions)[:3]) + ".")
        if any(l[5] and (l[0] in ("S", "event") or l[6]) for l in links):
            topics.append("показ")
        if any(l[0] == "unlock_decision_tooltip" for l in links):
            topics.append("подсказка решения")
        if any(l[0] == "has_completed_focus" and l[2] == "available" for l in links):
            topics.append("доп. требование")
        if any(l[5] and l[-1] in FOREIGN for l in links):
            topics.append("дипломатия в подсказке")
        if x.get("warning"):
            notes.append(
                "В предупреждении упомянуты "
                + ", ".join(x["warning"])
                + ". Само предупреждение войны не начинает."
            )
        if not notes:
            if x["idea"]:
                notes.append("На время выбора применяется " + x["idea"] + ".")
            elif "completion_reward" not in fields:
                notes.append(
                    "Стандартного блока completion_reward нет. Проверить внешних читателей ID."
                )
            else:
                notes.append(
                    "Награда требует чтения блока completion_reward. Проверить вызовы по ID и локальные флаги."
                )
        found, cut = trace(n)
        if cut:
            topics.append("предел обхода")
        for tag, (via, k, dest, ph, sc) in found.items():
            topics.append(tag)
            if via:
                notes.append(
                    "Возможное продолжение через " + via + " → " + k + " " + dest + "."
                )
        topics = uniq(topics)
        x["topics"] = topics
        profiles.update(topics)
        for v in topics:
            examples.setdefault(v, x["i"])
        c.execute(
            "insert into study values(?,?,?,?,?,?)",
            (p, n, x["i"], x["days"], "|".join(topics), " ".join(notes)),
        )
    coverage = set()
    for b, i, path, mode, members, missing in trees(ff, treespec):
        nodes = {n: ff[n] for n in members}
        res = dict(analyse(nodes, mode))
        coverage.update(n for n in members if n > 0)
        counts["models"] += 1
        counts["placed"] += len(members)
        if mode == "loose":
            counts["loose"] += len(members)
        roles = Counter(q for v in res.values() for q in v["roles"])
        flags = Counter(q for v in res.values() for q in v["flags"])
        for g in res.values():
            if g["x"] is None:
                counts["noXY"] += 1
        counts["missing"] += len(missing)
        counts["inherited"] += sum(n < 0 for n in members)
        c.execute(
            "insert into tree values(?,?,?,?,?,?,?)",
            (
                p,
                b,
                i,
                path,
                mode,
                len(members),
                pack(dict(roles=roles, flags=flags, missing=missing)),
            ),
        )
        c.executemany(
            "insert into place values(?,?,?,?,?,?,?,?)",
            [
                (
                    p,
                    b,
                    n,
                    g["x"],
                    g["y"],
                    "|".join(g["roles"]),
                    g["notes"],
                    "|".join(g["flags"]),
                )
                for n, g in res.items()
            ],
        )
        export_xml(z, p, b, i, nodes, res, mode, missing)
    assert coverage == {n for n in ff if n > 0}
    cfg.update(count=counts, topics=profiles, first=examples, external=unresolved)
    c.execute("insert into project values(?,?,?)", (p, NAMES[p], pack(cfg)))
    for key in additions:
        CLASS.pop(key)
    c.commit()
    o.close()
    print(p, dict(counts), flush=True)


def build(work, output):
    output.mkdir(parents=True, exist_ok=True)
    db = output / DB
    if db.exists():
        raise FileExistsError(db)
    c = sqlite3.connect(db)
    init(c)
    van = {}
    vaninfo = {}
    with zipfile.ZipFile(
        output / "trees-xml.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=3
    ) as z:
        for p in PROJECTS:
            one(p, work, c, z, van, vaninfo)
    c.executescript(
        """create index find_id on record(p,k,i);create index by_name on record(i,k);
 create index forward on edge(p,n);create index inverse on edge(p,target,symbol);
 create index where_in on place(p,n);create index focusname on study(i);
 create index tree_id on tree(p,i);"""
    )
    c.close()


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:3]))
