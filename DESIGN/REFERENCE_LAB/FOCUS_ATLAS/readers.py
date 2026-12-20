"""Read the local game and text-only reference copies. No executing downloaded code."""

from pathlib import Path
import re, json, sqlite3, hashlib, subprocess, zipfile, os, sys, bisect
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

PROJECTS = dict(
    V=0,
    KRG=0,
    RT56=820260968,
    YUG=3754454429,
    CZE=3294016634,
    AUS=3628341830,
    KX=2076426030,
    MD=0,
    TGWR=3365515312,
    EAW=1826643372,
    OWB=2265420196,
    TFR=3350890356,
    TNO=2438003901,
    CWIC=1458561226,
    HUN=2285896333,
    RF=2815832636,
    ALB=2923378051,
    ROM=3093332656,
    JAP=3108186145,
    FRA=3133019320,
    USA=3275426911,
    TGWX=3557031692,
    DBR=3814990922,
)
BASE = {"USA": "RT56", "TGWX": "TGWR"}
GIT = {"KRG": "Kaiserreich/Kaiserreich-HOI4", "MD": "MillenniumDawn/Millennium-Dawn"}
STEAM = Path.home() / ".local/share/Steam/steamapps"
EVENTS = set(
    "country_event news_event unit_leader_event state_event operative_leader_event character_event".split()
)
KINDS = {
    "common/national_focus": "F",
    "common/continuous_focus": "F",
    "events": "E",
    "common/scripted_effects": "S",
    "common/scripted_triggers": "T",
    "common/decisions": "D",
    "common/on_actions": "A",
    "common/scripted_guis": "G",
    "common/ideas": "I",
    "common/dynamic_modifiers": "M",
    "common/scripted_localisation": "L",
    "common/scripted_localization": "L",
    "common/decisions/categories": "C",
}
FOCI = {"focus", "joint_focus", "shared_focus"}
TREES = {"focus_tree", "continuous_focus_palette"}
PHASES = {
    "completion_reward",
    "select_effect",
    "on_uncomplete",
    "cancel_effect",
    "complete_effect",
    "remove_effect",
    "cancel",
    "bypass",
    "enable",
    "available",
    "visible",
    "allow_branch",
    "trigger",
    "limit",
    "modifier",
    "timeout_effect",
    "immediate",
    "option",
    "ai_will_do",
    "complete_tooltip",
    "abort_effect",
    "on_remove",
    "on_add",
    "effect",
    "effects",
    "activation",
    "target_trigger",
    "allowed",
    "hidden_effect",
    "bypass_effect",
    "fire_only_once",
    "cost",
    "country",
}
PREVIEW = {
    "effect_tooltip",
    "custom_effect_tooltip",
    "complete_tooltip",
    "show_effect_as_tooltip",
    "show_ideas_tooltip",
    "tooltip",
    "show_focus",
    "custom_trigger_tooltip",
}
REL = {
    "союз": "create_faction add_to_faction set_faction_name add_to_tech_sharing_group add_to_faction_tech_sharing_group join_faction",
    "разрыв": "dismantle_faction remove_from_faction leave_faction dismantle_faction_if_leader",
    "война": "declare_war_on add_to_war join_war start_civil_war",
    "повод": "create_wargoal",
    "зависимость": "puppet set_autonomy set_autonomy_state release_puppet add_autonomy_score",
    "земли": "annex_country transfer_state transfer_state_to set_state_owner set_state_controller release release_on_controlled set_province_controller",
    "претензии": "add_state_core add_state_claim add_core_of add_claim_by remove_core_of remove_state_core remove_claim_by remove_state_claim",
    "мир": "white_peace end_wars peace_conference",
    "договор": "give_military_access give_guarantee create_operative_leader_mission give_resource_rights set_truce add_diplo_relation create_non_aggression_pact create_guarantee",
    "правительство": "set_politics set_party_name add_popularity promote_character set_country_leader_ideology set_cosmetic_tag change_tag_from",
    "строительство": "add_building_construction build_railway add_extra_state_shared_building_slots add_resource set_building_level",
    "армия": "add_equipment_to_stockpile create_unit create_corps_commander add_manpower army_experience navy_experience air_experience load_oob",
    "исследования": "add_tech_bonus add_research_slot add_doctrine_cost_reduction set_technology",
    "дух": "add_ideas remove_ideas swap_ideas add_timed_idea add_dynamic_modifier remove_dynamic_modifier modify_idea",
    "окно": "scoped_sound_effect play_song scoped_play_song open_window show_window",
    "срок": "activate_mission activate_targeted_decision activate_decision add_days_remove_decision add_days_mission_timeout",
    "древо": "load_focus_tree mark_focus_tree_layout_dirty complete_national_focus uncomplete_national_focus unlock_national_focus set_focus_tree",
    "внутри": "add_political_power add_stability add_war_support add_command_power add_offsite_building",
    "счётчик": "set_variable add_to_variable subtract_from_variable multiply_variable divide_variable clamp_variable",
}
CLASS = {w: k for k, v in REL.items() for w in v.split()}
# Store verbatim source separately from the semantic index. A repeated key is never overwritten.
WORD = r'"(?:\\.|[^"\\\n])*"|[^\s{}#=<>!"]+'
SCAN = re.compile(
    r"#[^\n]*|("
    + WORD
    + r")\s*([<>!=?]+)\s*(\{|"
    + WORD
    + r')|"(?:\\.|[^"\\\n])*"|[{}]'
)
LOC = re.compile(r'^\s*([^\s#:]+)\s*:\s*\d*\s*"(.*)"\s*(?:#.*)?$', re.M)


def clean(x):
    return x.strip('"')


class Node:
    __slots__ = ("k", "v", "a", "b", "c", "op")

    def __init__(self, k="", v="", a=0, b=0, op="="):
        self.k = k
        self.v = v
        self.a = a
        self.b = b
        self.c = []
        self.op = op

    def fields(self, k):
        return [n for n in self.c if n.k == k]

    def get(self, k, default=""):
        return next((n.v for n in self.c if n.k == k and n.v), default)

    def vals(self, k):
        return [n.v for n in self.c if n.k == k and n.v]

    def raw(self, t):
        return t[self.a : self.b]


def parse(t):
    root = Node()
    s = [root]
    issues = []
    for m in SCAN.finditer(t):
        key, op, v = m.groups()
        if key is not None:
            a = Node(clean(key), "" if v == "{" else clean(v), m.start(), m.end(), op)
            s[-1].c.append(a)
            if v == "{":
                s.append(a)
        elif m[0] == "}":
            if len(s) > 1:
                s.pop().b = m.end()
            else:
                issues.append(m.start())
        elif m[0] == "{":
            a = Node(a=m.start())
            s[-1].c.append(a)
            s.append(a)
    for a in s[1:]:
        issues.append(a.a)
        a.b = len(t)
    return root, issues


def links(n, known):
    def visit(children, path, phase, preview):
        for f in children:
            k = f.k
            v = f.v
            ph = phase or (
                k if k in PHASES or k.startswith("completion_reward_") else ""
            )
            if k == "option" and not phase:
                ph = "option " + f.get("name", "?")
            demo = preview or k in PREVIEW
            row = None
            if k in EVENTS and not (f.get("is_triggered_only") or f.fields("option")):
                row = ("event", v or f.get("id"))
            elif k in known and k not in CLASS:
                row = (known[k], k)
            elif k in ("events", "random_events") and not v:
                for m in re.finditer(
                    r"\b[\w.-]+\.\d+\b", re.sub(r"#[^\n]*", "", f.raw(ntext[0]))
                ):
                    yield ["event", m[0], ph, "/".join(path), k, int(demo), ""]
            elif k in (
                "has_completed_focus",
                "complete_national_focus",
                "uncomplete_national_focus",
                "has_focus_tree",
                "is_focus_available",
                "load_focus_tree",
                "focus_progress",
                "has_active_focus",
                "has_war_goal_against",
            ):
                row = (k, v or f.get("focus") or f.get("tree") or f.get("id"))
            elif k.endswith(
                ("_country_flag", "_global_flag", "_state_flag", "_character_flag")
            ):
                row = (k, v or f.get("flag"))
            elif k in (
                "activate_mission",
                "activate_decision",
                "activate_mission_tooltip",
                "activate_targeted_decision",
                "has_completed_decision",
                "has_active_mission",
                "has_active_decision",
                "remove_mission",
                "remove_decision",
                "unlock_decision_tooltip",
            ):
                row = (k, v or f.get("decision") or f.get("id"))
            elif k in (
                "has_country_flag_value",
                "has_dlc",
                "has_government",
                "has_idea",
                "has_dynamic_modifier",
                "has_country_leader",
                "is_in_faction_with",
                "has_war_with",
                "original_tag",
                "has_civil_war",
            ):
                row = (k, v or f.get("modifier") or f.get("character"))
            elif k in ("add_ideas", "remove_ideas") and not v:
                for key in re.findall(
                    r"[\w.:-]+",
                    re.sub(r"#[^\n]*", "", f.raw(ntext[0])).split("{", 1)[-1],
                ):
                    yield [k, key, ph, "/".join(path), key, int(demo), CLASS[k]]
            elif k in ("add_idea", "remove_idea") and path and path[-1] == "swap_ideas":
                row = (k, v)
            elif k in CLASS:
                row = (
                    k,
                    v
                    or next(
                        (
                            f.get(a)
                            for a in (
                                "target",
                                "country",
                                "state",
                                "type",
                                "idea",
                                "modifier",
                                "tag",
                                "var",
                                "name",
                                "autonomy_state",
                                "id",
                                "focus",
                                "resource",
                                "target_state",
                                "ruling_party",
                            )
                            if f.get(a)
                        ),
                        "",
                    )
                    or (f.c[0].k if f.c else ""),
                )
            if row:
                more = " ".join(
                    z.k + z.op + z.v
                    for z in f.c
                    if z.v
                    and (
                        z.k
                        in (
                            "template",
                            "relation",
                            "active",
                            "hours",
                            "days",
                            "random_days",
                            "random_hours",
                            "type",
                            "target",
                            "value",
                            "level",
                            "subject",
                            "autonomy_state",
                            "instant_build",
                            "state",
                            "ruling_party",
                            "bonus",
                            "uses",
                            "weeks",
                            "name",
                            "keep_completed",
                            "province",
                            "size",
                            "amount",
                            "tooltip",
                        )
                        or k in known
                        or k.endswith("_variable")
                    )
                )
                yield [*row, ph, "/".join(path), more, int(demo), CLASS.get(k, "")]
            if f.c:
                yield from visit(f.c, path + [k], ph, demo)

    yield from visit(n.c, [], "", False)


ntext = [""]


def pack(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def decode(b):
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def files(r, base, ext=".txt"):
    return [
        p
        for p in sorted((r / base).rglob("*"))
        if p.suffix.lower() == ext
        and p.is_file()
        and not p.is_symlink()
        and p.resolve().is_relative_to(r)
    ]


def roots(p, refs):
    if p == "V":
        return Path(
            os.getenv("HOI4_GAME_PATH", STEAM / "common/Hearts of Iron IV")
        ).resolve()
    if p in GIT:
        return (refs / p).resolve()
    return (
        Path(os.getenv("HOI4_WORKSHOP", STEAM / "workshop/content/394360"))
        / str(PROJECTS[p])
    ).resolve()


def events_in(n):
    for v in n.c:
        if (
            v.k in EVENTS
            and v.c
            and (
                v.get("title")
                or v.fields("option")
                or v.fields("immediate")
                or v.get("is_triggered_only")
                or v.get("hidden")
                or v.fields("desc")
            )
        ):
            yield v


def loc(r, db):
    d = {}
    for lang in ("english", "russian"):
        paths = sorted(
            (
                f
                for f in files(r, "localisation", ".yml")
                if "_l_" + lang in f.name.lower() or lang in f.parts
            ),
            key=lambda p: "replace" in p.parts,
        )
        for f in paths:
            b = f.read_bytes()
            db.execute(
                "insert or ignore into file values(?,?,?,?)",
                (str(f.relative_to(r)), digest(b), "loc", "[]"),
            )
            for m in LOC.finditer(decode(b)):
                key = m[1]
                text = m[2]
                if text and text != "$" + key + "$":
                    d[key] = text
    return d


def gettext(d, key):
    t = d.get(key, "")
    for _ in range(3):
        if "$" not in t:
            break
        t = re.sub(r"\$([\w.]+)\$", lambda m: d.get(m[1], m[0]), t)
    return t


def parts(n, k):
    return n.vals(k) + [
        m.v for b in n.fields(k) for m in b.c if m.k in ("text", "desc", "name") and m.v
    ]


def read_one(p, refs, out):
    r = roots(p, refs)
    assert (r / "common/national_focus").is_dir(), r
    if (out / (p + ".db")).exists():
        raise FileExistsError(out / (p + ".db"))
    db = sqlite3.connect(out / (p + ".db"))
    db.executescript("""pragma journal_mode=off;pragma synchronous=off;
 create table file(path text primary key,hash text,kind text,errors text);
 create table obj(n integer primary key,k text,i text,t text,path text,a int,b int,head text,body text,meta text,code text,links text);
 """)
    version = decode(
        (
            r / "launcher-settings.json" if p == "V" else r / "descriptor.mod"
        ).read_bytes()
    )
    sha = (
        subprocess.check_output(
            ["git", "-C", str(r), "rev-parse", "HEAD"], text=True
        ).strip()
        if p in GIT
        else ""
    )
    if p in GIT:
        assert not subprocess.check_output(
            ["git", "-C", str(r), "status", "--porcelain"]
        ).strip()
    settings = dict(
        version=version,
        hash=sha,
        root=str(r),
        replaced=re.findall(r'(?m)^\s*replace_path\s*=\s*"([^"]+)"', version),
        dlc=[],
        defines=[],
    )
    days = 7
    for f in files(r, "common/defines", ".lua"):
        for m in re.finditer(
            r"(?im)^[ \t]*(?:NDefines\.NFocus\.)?FOCUS_POINT_DAYS\s*=\s*([0-9.]+)",
            decode(f.read_bytes()),
        ):
            days = float(m[1])
            settings["defines"].append([str(f.relative_to(r)), days])
    settings["days"] = days
    kinds = {}
    for base, k in KINDS.items():
        for f in files(r, base):
            kinds[f] = k
    if p == "V":
        for directory in ("dlc", "integrated_dlc"):
            for f in files(r, directory, ".dlc"):
                settings["dlc"].append(str(f.relative_to(r)))
            for f in files(r, directory):
                for base, k in KINDS.items():
                    if "/" + base + "/" in f.as_posix():
                        kinds[f] = k
            for f in files(r, directory, ".zip"):
                with zipfile.ZipFile(f) as z:
                    relevant = [
                        s
                        for s in z.namelist()
                        if s.endswith(".txt") and any(base + "/" in s for base in KINDS)
                    ]
                    if relevant:
                        raise ValueError((f, relevant))
    db.execute("create table config(data text)")
    db.execute("insert into config values(?)", (pack(settings),))
    known = {}
    for f, k in kinds.items():
        if k in ("S", "T"):
            for x in parse(decode(f.read_bytes()))[0].c:
                if x.c:
                    known[x.k] = k
    d = loc(r, db)
    nums = Counter()
    for f, k in kinds.items():
        b = f.read_bytes()
        s = decode(b)
        ntext[0] = s
        name = str(f.relative_to(r))
        root, bad = parse(s)
        nl = [m.start() for m in re.finditer("\n", s)]
        line = lambda i: 1 + bisect.bisect_left(nl, i)
        db.execute(
            "insert into file values(?,?,?,?)",
            (name, digest(b), k, pack(list(map(line, bad)))),
        )
        const = {m.k: m.v for m in root.c if m.k.startswith("@")}

        def put(q, x, i, tree="", code=None, head="", body="", meta=None):
            if not i:
                i = "?" + f.name + ":" + str(line(x.a))
            data = meta or {}
            if q == "E":
                titles = parts(x, "title")
                descs = parts(x, "desc")
                head = " / ".join(dict.fromkeys(gettext(d, j) or j for j in titles))
                body = "\n".join(dict.fromkeys(gettext(d, j) or j for j in descs))
                data.update(
                    opts=[
                        [u.get("name"), gettext(d, u.get("name"))]
                        for u in x.fields("option")
                    ],
                    kind=x.k,
                )
            elif q == "F":
                title = x.get("text") or i
                head = gettext(d, title) or gettext(d, i)
                body = gettext(d, title + "_desc") or gettext(d, i + "_desc")
                m = lambda z: const.get(z, z)
                data.update(
                    kind=x.k,
                    rel=x.get("relative_position_id"),
                    x=m(x.get("x")),
                    y=m(x.get("y")),
                    cost=m(x.get("cost")),
                    req=[u.vals("focus") for u in x.fields("prerequisite")],
                    ex=[
                        w
                        for u in x.fields("mutually_exclusive")
                        for w in u.vals("focus")
                    ],
                    off=[[m(u.get("x")), m(u.get("y"))] for u in x.fields("offset")],
                    fields=[u.k for u in x.c],
                    icon=x.get("icon"),
                    idea=x.get("idea"),
                )
            elif q not in ("B", "S", "T", "A", "G", "L"):
                head = gettext(d, i)
                body = gettext(d, i + "_desc")
            refs = list(links(x, known))
            db.execute(
                "insert into obj(k,i,t,path,a,b,head,body,meta,code,links) values(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    q,
                    i,
                    tree,
                    name,
                    line(x.a),
                    line(x.b - 1),
                    head,
                    body,
                    pack(data),
                    x.raw(s) if code is None else code,
                    pack(refs),
                ),
            )
            nums[q] += 1

        if k == "F":

            def findnodes(a, tree=""):
                for x in a.c:
                    if x.k in TREES and x.c:
                        treeid = x.get("id") or "?" + f.stem + ":" + str(line(x.a))
                        h = Node(x.k, a=x.a, b=x.b)
                        h.c = [u for u in x.c if u.k not in FOCI or u.v]
                        put(
                            "B",
                            h,
                            treeid,
                            code="\n".join(u.raw(s) for u in h.c),
                            meta=dict(
                                shared=h.vals("shared_focus") + h.vals("joint_focus"),
                                kind=x.k,
                            ),
                        )
                        findnodes(x, treeid)
                    elif x.k in FOCI and x.c:
                        if x.get("id") or (
                            x.k != "focus"
                            or x.fields("completion_reward")
                            or x.fields("icon")
                        ):
                            put("F", x, x.get("id"), tree)
                        findnodes(x, tree)
                    elif x.c:
                        findnodes(x, tree)

            findnodes(root)
        elif k == "E":
            for x in root.c:
                if x.k in EVENTS and x.c:
                    put(k, x, x.get("id"))
            for y in root.c:
                if y.k in EVENTS:
                    for e in events_in(y):
                        put(k, e, e.get("id"))
        elif k == "L":
            for x in root.c:
                if x.c:
                    put(k, x, x.get("name") or x.k)
        elif k in ("D", "A", "I", "G"):
            for parent in root.c:
                for x in parent.c:
                    if not x.c:
                        continue
                    if k == "I" and parent.k == "ideas":
                        for u in x.c:
                            if u.c:
                                put(k, u, u.k, x.k)
                    else:
                        put(k, x, x.k, parent.k)
        else:
            for x in root.c:
                if x.c:
                    put(k, x, x.k)
    db.executescript("create index id on obj(k,i);create index tree on obj(t);")
    db.commit()
    db.close()
    print(p, dict(nums), flush=True)


if __name__ == "__main__":
    refs, out = map(Path, sys.argv[1:3])
    out.mkdir(exist_ok=True, parents=True)
    import multiprocessing

    with ProcessPoolExecutor(
        int(os.getenv("NW_JOBS", "2")), mp_context=multiprocessing.get_context("fork")
    ) as pool:
        jobs = [pool.submit(read_one, p, refs, out) for p in (sys.argv[3:] or PROJECTS)]
        for job in jobs:
            job.result()
