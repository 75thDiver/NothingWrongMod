"""Static corpus survey, using only local files. No module from a reference is imported."""

import argparse, csv, hashlib, os, re, sys, multiprocessing
from collections import Counter, defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from atlas import STEAM, IDS, blocks, first, kind, EVENTS, FOCUS

WORKSHOP = {
    **IDS,
    "CWM": 1364520259,
    "TFM": 3350892196,
    "RU1": 2850641233,
    "RU2": 3585920882,
    "RU3": 3718436673,
}
REPOS = {
    "B4": "B4",
    "KRG": "KR",
    "MD": "MD",
    "TGW": "TGW/mod/thegreatwar",
    "NV": "NV",
    "EOA": "EOA",
    "FN": "FN",
    "CWG": "CW/Cold War Iron Curtain",
    "OWG": "OW/oldworldblues",
    "LOTR": "LOTR",
}
FIELDS = "files text bytes lines loc_keys loc_bom_missing focuses events decisions effects triggers gui dirty timer daily weekly monthly loops wide meta arrays ai buildings research units modifiers".split()
TEXT = {
    ".txt",
    ".yml",
    ".yaml",
    ".gfx",
    ".gui",
    ".lua",
    ".csv",
    ".mod",
    ".asset",
    ".mapmode",
    ".settings",
    ".shader",
    ".fx",
    ".fxh",
    ".json",
    ".anim",
    ".sfx",
    ".music",
}
SCRIPTS = {
    "common",
    "events",
    "history",
    "interface",
    "tutorial",
    "country_metadata",
    "scenario_templates",
    "map",
    "sound",
    "music",
    "portraits",
    "gfx",
}
COUNTS = {
    "timer": "days_mission_timeout days_remove days_re_enable",
    "loops": "while_loop_effect for_loop_effect for_each_loop for_each_scope_loop",
    "wide": "every_country every_state every_possible_country every_province",
    "meta": "meta_effect meta_trigger",
    "arrays": "add_to_array add_to_temp_array remove_from_array remove_from_temp_array clear_array clear_temp_array resize_array resize_temp_array",
    "ai": "ai_will_do ai_chance ai_strategy add_ai_strategy",
    "buildings": "add_building_construction set_building_level add_extra_state_shared_building_slots build_railway",
    "research": "add_tech_bonus set_technology add_research_slot add_doctrine_cost_reduction",
    "units": "create_unit transfer_units_fraction add_equipment_to_stockpile create_equipment_variant",
    "modifiers": "add_dynamic_modifier remove_dynamic_modifier add_timed_idea swap_ideas",
}
KEYS = {k: cat for cat, keys in COUNTS.items() for k in keys.split()}
LOC = re.compile(rb"(?m)^[ \t]*[^\s#:]+:[0-9]*[ \t]*\x22")


def measure(rel, data):
    r = Counter(
        text=1, lines=data.count(b"\n") + int(bool(data) and not data.endswith(b"\n"))
    )
    if (
        rel.suffix.lower() in (".yml", ".yaml")
        and rel.parts[0].lower() == "localisation"
    ):
        r["loc_keys"] = sum(1 for _ in LOC.finditer(data))
        r["loc_bom_missing"] = int(not data.startswith(b"\xef\xbb\xbf"))
        return r
    if (
        rel.suffix.lower() not in {".txt", ".gui", ".gfx", ".asset"}
        or rel.parts[0] not in SCRIPTS
    ):
        return r
    cat = kind(rel)
    for k, i, j, f, stack in blocks(data.decode("utf-8-sig", "replace")):
        if not stack:
            if k in EVENTS and cat == "events" and first(f, "id"):
                r["events"] += 1
            if cat == "common/scripted_effects":
                r["effects"] += 1
            if cat == "common/scripted_triggers":
                r["triggers"] += 1
        if k in FOCUS and cat == "common/national_focus" and first(f, "id"):
            r["focuses"] += 1
        if len(stack) == 1:
            if cat == "common/decisions":
                r["decisions"] += 1
            if cat == "common/scripted_guis":
                r["gui"] += 1
                if first(f, "dirty"):
                    r["dirty"] += 1
            if cat == "common/on_actions":
                for freq in ["daily", "weekly", "monthly"]:
                    if k == "on_" + freq or k.startswith("on_" + freq + "_"):
                        r[freq] += 1
        for key, v in f:
            if key in KEYS:
                r[KEYS[key]] += 1
    return r


def files(root, project):
    for base, dirs, filenames in os.walk(root):
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and (
                project != "NW" or Path(base) != root or d in SCRIPTS | {"localisation"}
            )
        )
        for name in sorted(filenames):
            p = Path(base) / name
            if not p.is_symlink() and (
                project != "NW" or p.parent != root or name == "descriptor.mod"
            ):
                yield p


def run(job):
    project, root, out = job
    groups = defaultdict(Counter)
    with (out / (project + ".csv")).open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["path", "sha256", *FIELDS])
        for path in files(root, project):
            rel = path.relative_to(root)
            rec = Counter(files=1, bytes=path.stat().st_size)
            digest = ""
            if path.suffix.lower() in TEXT:
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                rec.update(measure(rel, data))
            group = rel.parts[0] if len(rel.parts) > 1 else "."
            if group == "common" and len(rel.parts) > 2:
                group += "/" + rel.parts[1]
            groups[group].update(rec)
            writer.writerow([str(rel), digest, *[rec[k] for k in FIELDS]])
    print(project, sum(x["files"] for x in groups.values()), flush=True)
    return project, groups


def roots(a):
    return {
        "NW": PROJECT,
        "V": a.game,
        **{k: a.workshop / str(v) for k, v in WORKSHOP.items()},
        **{k: a.git / v for k, v in REPOS.items()},
        "MD": a.md or a.git / "MD",
    }


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path, default=STEAM / "common/Hearts of Iron IV")
    p.add_argument("--workshop", type=Path, default=STEAM / "workshop/content/394360")
    p.add_argument("--git", type=Path, default=Path("/tmp/ref2"))
    p.add_argument("--md", type=Path)
    return p


def main():
    parser = arguments()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--only", nargs="+")
    a = parser.parse_args()
    base = roots(a)
    out = a.out.resolve()
    todo = a.only or list(base)
    for name in todo:
        if name not in base or not base[name].is_dir():
            parser.error("Missing " + name)
        if out.is_relative_to(base[name].resolve()):
            parser.error("Write outside input trees")
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(
        a.jobs, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        results = dict(pool.map(run, [(k, base[k], out) for k in todo]))
    for detailed, filename in [(True, "directories.csv"), (False, "overview.csv")]:
        with (out / filename).open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["project", "area", *FIELDS])
            for k, groups in results.items():
                if not detailed:
                    groups = {"all": sum(groups.values(), Counter())}
                for area, r in sorted(groups.items()):
                    w.writerow([k, area, *[r[f] for f in FIELDS]])


if __name__ == "__main__":
    main()
