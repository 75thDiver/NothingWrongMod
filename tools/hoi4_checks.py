"""Static HOI4 checks. No evaluation of user scripts and no edits to the mod."""

import re
from collections import Counter, defaultdict
from pathlib import Path
from pdx_source import atom, parse, val, vals, walk

SCRIPT_DIRS = "common events history interface portraits music sound gfx".split()
EVENTS = {
    "country_event",
    "news_event",
    "state_event",
    "unit_leader_event",
    "operative_leader_event",
}
FOCUS_LINKS = {
    "has_completed_focus",
    "complete_national_focus",
    "uncomplete_national_focus",
    "focus",
    "shared_focus",
    "relative_position_id",
}
OOB = {"set_oob", "set_naval_oob", "set_air_oob", "load_oob", "oob"}
PREFIX = re.compile(r"(?i)^nw(?:b|\d+)?_")
NUMBERED = re.compile(r"(?i)(?:^|[^A-Za-z0-9])(?:nw\d+|\d+_nw)(?=_|\.|\b)")
EVENT_ID = re.compile(r"^[A-Za-z0-9_]+\.\d+$")


def prerequisites(focus):
    return [
        tuple(atom(v) for v in vals(group, "focus"))
        for group in vals(focus, "prerequisite")
    ]


def blocked(requirements):
    """Fixed point: a cycle with an achievable OR alternative is not a deadlock."""
    locked = set(requirements)
    while True:
        ready = {
            k
            for k in locked
            if all(
                any(v in requirements and v not in locked for v in g)
                for g in requirements[k]
            )
        }
        if not ready:
            return locked
        locked.difference_update(ready)


def direct_events(node):
    if node.key in EVENTS:
        return (
            atom(val(node.value, "id"))
            if isinstance(node.value, list)
            else atom(node.value)
        )


def scripts(root):
    yield root / "descriptor.mod"
    for folder in SCRIPT_DIRS:
        for path in sorted((root / folder).rglob("*")):
            if (
                not (folder == "gfx" and path.suffix == ".txt")
                and path.suffix in {".txt", ".gfx", ".gui", ".asset", ".sfx", ".music"}
                and path.is_file()
            ):
                yield path


class Scan:
    def __init__(self, root, game=None):
        self.root = root
        self.game = game
        self.errors = []
        self.warnings = []
        self.seen = Counter()
        self.index = defaultdict(dict)
        self.links = defaultdict(list)
        self.joint = {}
        self.trees = {}
        self.focuses = {}
        self.locations = {}
        self.passed = 0

    def check(self, where, ok, reason):
        if ok:
            self.passed += 1
        else:
            self.errors.append(f"{where}: {reason}")

    def define(self, kind, key, where):
        self.check(where, isinstance(key, str) and bool(key), f"missing {kind} ID")
        if not isinstance(key, str) or not key:
            return
        prev = self.index[kind].get(key)
        self.check(where, not prev, f"duplicate {kind} {key}, first at {prev}")
        self.index[kind][key] = where

    def focus(self, f, where, kind):
        name = atom(val(f, "id"))
        self.define("focus", name, where)
        if not isinstance(name, str):
            return
        for child in f:
            if not child.key:
                self.errors.append(f"{where}: {name} field missing assignment")
        self.focuses[name] = f
        self.locations[name] = where
        self.seen[kind] += 1
        for group in prerequisites(f):
            self.check(
                where,
                group and all(isinstance(x, str) for x in group),
                f"{name} empty or invalid prerequisite",
            )
        for field in ("x", "y"):
            value = atom(val(f, field, "0"))
            self.check(
                where,
                isinstance(value, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", value),
                f"{name} invalid {field}",
            )
        if kind == "joint_focus":
            self.joint[name] = prerequisites(f)
            if "nw_new_russia_joint.txt" in where:
                for key in ("allow_branch", "available", "joint_trigger"):
                    blocks = vals(f, key)
                    ok = any(
                        n.key == "nw_new_russia_joint_member" and n.value == "yes"
                        for group in blocks
                        if isinstance(group, list)
                        for n in walk(group)
                    )
                    self.check(where, ok, f"{name} missing member gate in {key}")

    def naming(self, path, source):
        rel = path.relative_to(self.root).as_posix()
        self.check(rel, not NUMBERED.search(rel), "versioned NW path")
        if rel.startswith(
            ("events/", "common/", "localisation/", "interface/")
        ) and not path.name.startswith("nw_"):
            if self.game:
                self.check(
                    rel,
                    (self.game / rel).is_file(),
                    "custom files require nw_ unless replacing vanilla",
                )
        for i, line in enumerate(source.splitlines(), 1):
            if NUMBERED.search(line.split("#", 1)[0]):
                self.errors.append(f"{rel}:{i}: versioned NW identifier")

    def file(self, path):
        rel = path.relative_to(self.root).as_posix()
        try:
            src = path.read_text(encoding="utf-8-sig")
            self.naming(path, src)
            nodes = parse(src)
        except (OSError, ValueError, RecursionError) as exc:
            self.errors.append(f"{rel}:{exc}")
            return
        self.seen["scripts"] += 1
        from bisect import bisect_left

        endings = [m.start() for m in re.finditer("\n", src)]

        def at(n):
            return f"{rel}:{bisect_left(endings,n.begin)+1}"

        for i, n in enumerate(nodes):
            if rel.startswith("common/synchronized_dynamic_tokens/"):
                if n.key or not isinstance(n.value, str) or not re.fullmatch(r"[a-zA-Z0-9_]+", n.value):
                    self.errors.append(f"{at(n)}: expected one synchronized token name")
                continue
            if not n.key and not (
                i
                and isinstance(n.value, list)
                and nodes[i - 1].value in ("rgb", "hsv", "hsv360")
            ):
                self.errors.append(f"{at(n)}: top-level value without assignment")
            if rel.startswith("common/ideas/") and n.key == "ideas":
                for group in n.value:
                    if isinstance(group.value, list):
                        for idea in group.value:
                            if (
                                idea.key
                                and PREFIX.match(idea.key)
                                and isinstance(idea.value, list)
                            ):
                                self.define("idea", idea.key, at(idea))
            if (
                rel.startswith("common/dynamic_modifiers/")
                and n.key
                and PREFIX.match(n.key)
            ):
                self.define("dynamic", n.key, at(n))
            if (
                rel.startswith("common/decisions/")
                and n.key
                and isinstance(n.value, list)
            ):
                if rel.startswith("common/decisions/categories/"):
                    if PREFIX.match(n.key):
                        self.define("category", n.key, at(n))
                else:
                    if PREFIX.match(n.key):
                        self.links["category"].append((n.key, at(n)))
                    for option in n.value:
                        if option.key and PREFIX.match(option.key):
                            self.define("decision", option.key, at(option))
            if rel.startswith("common/characters/") and n.key == "characters":
                for character in n.value:
                    if character.key and PREFIX.match(character.key):
                        self.define("character", character.key, at(character))
            if rel.startswith("common/national_focus/"):
                if n.key == "search_filter_prios":
                    continue
                if n.key == "focus_tree" and isinstance(n.value, list):
                    tid = atom(val(n.value, "id"))
                    self.define("tree", tid, at(n))
                    if isinstance(tid, str):
                        self.trees[tid] = n.value
                    for child in n.value:
                        if child.key == "focus" and isinstance(child.value, list):
                            self.focus(child.value, at(child), "focus")
                elif n.key in ("joint_focus", "shared_focus") and isinstance(
                    n.value, list
                ):
                    self.focus(n.value, at(n), n.key)
                else:
                    self.errors.append(f"{at(n)}: invalid focus root {n.key}")
            if rel.startswith("events/"):
                if n.key == "add_namespace":
                    self.index["namespace"][atom(n.value)] = at(n)
                elif n.key in EVENTS:
                    eid = direct_events(n)
                    self.define("event", eid, at(n))
                    if isinstance(eid, str) and eid.lower().startswith("nw"):
                        self.check(
                            at(n),
                            EVENT_ID.fullmatch(eid)
                            and eid.split(".")[0] in self.index["namespace"],
                            f"invalid event or missing namespace {eid}",
                        )
            if rel.startswith(
                ("common/scripted_triggers/", "common/scripted_effects/")
            ):
                self.define("call", n.key, at(n))
            if rel.startswith("history/countries/") and n.key in ("else", "else_if"):
                self.errors.append(
                    f"{at(n)}: standalone {n.key} in country history, use a second if with inverted limit"
                )
        roots = {id(n) for n in nodes}
        for n in walk(nodes):
            key = n.key
            if not key:
                continue
            # HOI4 1.20.2.1 rejected these spellings even in valid blocks.
            if rel.startswith(("events/", "common/national_focus/", "common/decisions/")):
                if key == "add_army_experience":
                    self.errors.append(f"{at(n)}: use army_experience, not {key}")
                if key == "political_power" and n.op in ("<", ">", "<=", ">="):
                    self.errors.append(f"{at(n)}: compare has_political_power, not {key}")
            if isinstance(n.value, list):
                if key in ("add_ideas", "remove_ideas"):
                    for item in n.value:
                        if (
                            not item.key
                            and isinstance(item.value, str)
                            and PREFIX.match(item.value)
                        ):
                            self.links["idea"].append((item.value, at(item)))
                if key in (
                    "has_dynamic_modifier",
                    "add_dynamic_modifier",
                    "remove_dynamic_modifier",
                ):
                    target = atom(val(n.value, "modifier"))
                    if isinstance(target, str) and PREFIX.match(target):
                        self.links["dynamic"].append((target, at(n)))
                if key == "advisor":
                    idea = atom(val(n.value, "idea_token"))
                    if isinstance(idea, str) and PREFIX.match(idea):
                        self.index["advisor"][idea] = at(n)
                if key == "add_advisor_role":
                    for a in vals(n.value, "advisor"):
                        for field in (
                            "allowed",
                            "available",
                            "visible",
                            "on_add",
                            "on_remove",
                            "can_be_fired",
                        ):
                            if isinstance(val(a, field), list) and val(a, field):
                                self.errors.append(
                                    f"{at(n)}: {field} in runtime advisor, use a database advisor"
                                )
                if key == "NOR" and any(x.key == "is_core_of" for x in n.value):
                    self.errors.append(
                        f"{at(n)}: NOR resolves to Norway, use NOT with OR for state conditions"
                    )
                if key.lower() == "spritetype":
                    name = atom(val(n.value, "name"))
                    if name and "_nw" in name.lower():
                        self.define("sprite", name, at(n))
                if (
                    key == "allowed"
                    and rel.startswith("common/decisions/")
                    and val(n.value, "has_character")
                ):
                    self.errors.append(
                        f"{at(n)}: has_character is not supported in decision allowed"
                    )
                if key == "load_focus_tree":
                    tree = atom(val(n.value, "tree"))
                    if isinstance(tree, str) and PREFIX.match(tree):
                        self.links["tree"].append((tree, at(n)))
                if key in EVENTS and id(n) not in roots:
                    eid = direct_events(n)
                    if isinstance(eid, str) and eid.lower().startswith("nw"):
                        self.links["event"].append((eid, at(n)))
                continue
            value = atom(n.value)
            if PREFIX.match(value):
                if key in (
                    "has_idea",
                    "add_ideas",
                    "remove_ideas",
                    "idea",
                    "add_idea",
                    "remove_idea",
                ):
                    self.links["idea"].append((value, at(n)))
                if key in (
                    "activate_mission",
                    "has_active_mission",
                    "remove_mission",
                    "mission",
                    "activate_decision",
                    "remove_decision",
                ):
                    self.links["decision"].append((value, at(n)))
                if key in ("recruit_character", "has_character", "promote_character"):
                    self.links["character"].append((value, at(n)))
            if key in FOCUS_LINKS and PREFIX.match(value):
                self.links["focus"].append((value, at(n)))
            if key in EVENTS and value.lower().startswith("nw"):
                self.links["event"].append((value, at(n)))
            if key == "has_focus_tree" and PREFIX.match(value):
                self.links["tree"].append((value, at(n)))
            if key in OOB and PREFIX.match(value):
                self.links["asset"].append(("history/units/" + value + ".txt", at(n)))
            if (
                key.lower()
                in (
                    "texturefile",
                    "picture",
                    "large",
                    "small",
                    "medium",
                    "file",
                    "texture",
                )
                and value.lower().startswith(("gfx/", "sound/", "music/"))
                and "nw" in value.lower()
            ):
                self.links["asset"].append((value, at(n)))
            if (
                key in ("icon", "picture")
                and value.startswith("GFX_")
                and "_nw" in value.lower()
            ):
                self.links["sprite"].append((value, at(n)))
            if (
                PREFIX.match(key)
                and value in ("yes", "no")
                and rel.startswith(("common/", "events/", "history/"))
            ):
                self.links["call"].append((key, at(n)))

    def finish(self, loc):
        for kind, links in self.links.items():
            for value, where in links:
                if kind == "asset":
                    ok = (self.root / value).is_file() or bool(
                        self.game and (self.game / value).is_file()
                    )
                else:
                    ok = value in self.index[kind] or (
                        kind == "idea" and value in self.index["advisor"]
                    )
                self.check(where, ok, f"unknown {kind} {value}")
        for name, focus in self.focuses.items():
            if name.startswith("NW"):
                for suffix in ("", "_desc"):
                    self.check(
                        self.locations[name],
                        name + suffix in loc,
                        f"missing Russian key {name+suffix}",
                    )
            for field in ("prerequisite", "mutually_exclusive"):
                for group in vals(focus, field):
                    for other in vals(group, "focus"):
                        target = atom(other)
                        self.check(
                            self.locations[name],
                            target in self.focuses and target != name,
                            f"{field} {name} -> {target}",
                        )
        for name in sorted(
            blocked({k: prerequisites(v) for k, v in self.focuses.items()})
        ):
            self.errors.append(
                f"{self.locations[name]}: unreachable prerequisite chain {name}"
            )


def reference_scan(game):
    """Ten groups from the installed game. The mod never inherits exceptions for these."""
    groups = {
        "focuses": ["common/national_focus"],
        "decisions": ["common/decisions"],
        "effects": ["common/scripted_effects"],
        "triggers": ["common/scripted_triggers"],
        "hooks": ["common/on_actions"],
        "ideas": ["common/ideas"],
        "characters": ["common/characters"],
        "events": ["events"],
        "history": ["history/countries", "history/units"],
        "interface": ["interface"],
    }
    result = {}
    for family, dirs in groups.items():
        failures = []
        count = 0
        for folder in dirs:
            for file in sorted((game / folder).rglob("*")):
                if file.suffix not in (
                    {".gui", ".gfx"} if family == "interface" else {".txt"}
                ):
                    continue
                count += 1
                try:
                    parse(file.read_text(encoding="utf-8-sig"))
                except (ValueError, RecursionError) as exc:
                    failures.append(f"{file.relative_to(game)}:{exc}")
        result[family] = {
            "files": count,
            "parsed": count - len(failures),
            "diagnostics": failures,
        }
    return result


def scenario_views(tid, tree, joint, positions):
    """Project scenarios with known gates. Keep unknown gates potentially visible."""
    base = {atom(val(f, "id")): f for f in vals(tree, "focus")}
    eagle = "NW_RP_eagle"
    if tid == "NW_SOV_tree":
        cases = ("imperial", "civil_war", "republic", "communes")
    else:
        cases = ("default", "civil_war")
    for mode in cases:
        republic = mode in ("republic", "communes")
        members = dict(base)
        if mode == "civil_war":
            members.update(joint)
        hidden = set()
        shifts = {}
        for key, f in members.items():
            allow = val(f, "allow_branch", [])
            if val(allow, "has_completed_focus") == eagle and not republic:
                hidden.add(key)
            if val(val(allow, "NOT", []), "has_completed_focus") == eagle and republic:
                hidden.add(key)
            gate = val(allow, "OR", [])
            if (
                val(gate, "has_country_flag") == "nw_free_mandates"
                and val(gate, "has_completed_focus") == "NW_RP_anarchists"
                and mode != "communes"
            ):
                hidden.add(key)
            for offset in vals(f, "offset"):
                trigger = val(offset, "trigger", [])
                if (
                    val(trigger, "has_focus_tree") == tid
                    or republic
                    and val(trigger, "has_completed_focus") == eagle
                ):
                    shifts[key] = tuple(
                        float(val(offset, axis, "0")) for axis in ("x", "y")
                    )
        dependencies = {key: prerequisites(f) for key, f in members.items()}
        while True:
            invisible = {
                key
                for key, groups in dependencies.items()
                if any(
                    group and all(parent in hidden for parent in group)
                    for group in groups
                )
            }
            if invisible <= hidden:
                break
            hidden.update(invisible)
        view = {}
        for key in members:
            if key in hidden:
                continue
            x, y = positions[key]
            parent = key
            path = set()
            while parent in members and parent not in path:
                path.add(parent)
                dx, dy = shifts.get(parent, (0, 0))
                x += dx
                y += dy
                parent = atom(val(members[parent], "relative_position_id"))
            view[key] = (x, y)
        yield mode, view
