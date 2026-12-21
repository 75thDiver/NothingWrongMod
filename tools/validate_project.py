"""Portable, read-only source checks. Does not emulate or launch HOI4."""

from pathlib import Path
import json
import argparse
import os
import subprocess
import sys
import traceback

from hoi4_checks import Scan, scripts
import re

from pdx_source import atom, parse, val, vals, walk

MOD = Path(__file__).resolve().parents[1]


def validate(scan):
    checks = []
    warnings = scan.warnings

    def check(name, condition):
        if not condition:
            scan.errors.append(name)
            return
        checks.append(name)

    def load(path):
        return parse(path.read_text(encoding="utf-8-sig"))

    # Unexpanded dollar arguments broke focus loading on Operation Postern.
    # Check only script tokens, ignoring comments and localised string values.
    for path in sorted((MOD / "common/scripted_effects").glob("nw_*.txt")):
        for n in walk(load(path)):
            for token in (n.key, n.value):
                if isinstance(token, str) and re.fullmatch(r"\$[a-zA-Z_0-9]+\$", token):
                    check(f"{path.name}: unresolved scripted effect token {token}", False)

    # Only direct children of an ideology group's types block register as subtypes.
    subtypes = {}
    for path in sorted((MOD / "common/ideologies").glob("*.txt")):
        for ideologies in vals(load(path), "ideologies"):
            for group in ideologies:
                for types in vals(group.value, "types"):
                    for subtype in types:
                        check(
                            f"{path.name}: unique ideology subtype {subtype.key}",
                            subtype.key is not None and subtype.key not in subtypes,
                        )
                        subtypes[subtype.key] = group.key
                    check(
                        f"{path.name}: custom subtypes are direct children of {group.key}.types",
                        all(
                            not node.key or not node.key.startswith("nw_")
                            for subtype in types
                            for node in walk(subtype.value)
                        ),
                    )

    custom_subtype_ref = re.compile(
        r'\b(?:ideology|has_country_leader_ideology)\s*=\s*"?(nw_\w+)'
    )
    for folder in ("common", "events", "history"):
        for path in sorted((MOD / folder).rglob("*.txt")):
            source = path.read_text(encoding="utf-8-sig", errors="replace")
            for subtype in set(
                custom_subtype_ref.findall(re.sub(r"(?m)#.*$", "", source))
            ):
                check(
                    f"{path.relative_to(MOD)}: registered ideology subtype {subtype}",
                    subtype in subtypes,
                )

    # Engine only registers hooks within the on_actions container.
    for path in sorted((MOD / "common/on_actions").glob("*.txt")):
        nodes = load(path)
        check(
            str(path.relative_to(MOD)) + ": on_actions root container",
            all(
                node.key == "on_actions" and isinstance(node.value, list)
                for node in nodes
            ),
        )

    focuses = scan.focuses
    trees = scan.trees
    contracts = json.loads((MOD / "tools/new_russia_joint.json").read_text())
    actual = {
        key: [list(g) for g in groups]
        for key, groups in scan.joint.items()
        if "nw_new_russia_joint.txt" in scan.locations[key]
    }
    for key in sorted(contracts.keys() | actual.keys()):
        check(
            f"{key}: New Russia joint dependencies",
            contracts.get(key) == actual.get(key),
        )
    for tid in ("NW_SOV_tree", "NW_generic_development", "NW_POL_free_tree", "NW_FIN_free_tree"):
        check(
            f"{tid}: New Russia entry point",
            vals(trees.get(tid, []), "shared_focus").count("NW_NR_cooperation") == 1,
        )
    for focus_id, focus in focuses.items():
        for prerequisite in vals(focus, "prerequisite"):
            references = [atom(item) for item in vals(prerequisite, "focus")]
            check(
                focus_id + ": prerequisites exist",
                all(reference in focuses for reference in references),
            )
            if len(references) > 1:
                scan.seen["alternative_groups"] += 1
        for reference in vals(focus, "relative_position_id"):
            check(focus_id + ": relative parent exists", atom(reference) in focuses)

    positions = {}
    pending = set()

    def position(focus_id):
        if focus_id not in focuses or focus_id in pending:
            scan.errors.append(f"missing relative parent or cycle at {focus_id}")
            return (0, 0)
        if focus_id in positions:
            return positions[focus_id]
        check(focus_id + ": no relative-position cycle", focus_id not in pending)
        pending.add(focus_id)
        focus = focuses[focus_id]
        x = float(val(focus, "x", "0"))
        y = float(val(focus, "y", "0"))
        parent = atom(val(focus, "relative_position_id"))
        if parent:
            parent_x, parent_y = position(parent)
            x += parent_x
            y += parent_y
        positions[focus_id] = (x, y)
        pending.remove(focus_id)
        return x, y

    for focus_id in focuses:
        position(focus_id)

    for tree_id, tree in trees.items():
        if tree_id in ("NW_POL_tree", "NW_POL_free_tree"):
            from poland_views import polish_views

            layouts = polish_views(tree_id, tree, focuses, actual, positions)
        elif tree_id == "NW_AUS_tree":
            from danube_views import austrian_views

            layouts = austrian_views(tree, positions)
        elif tree_id == "NW_GER_tree":
            from validate_ger_parliament import german_views

            layouts = (
                (case, {k: positions[k] for k in visible})
                for case, visible in german_views(tree).items()
            )
        elif tree_id in ("NW_SOV_tree", "NW_generic_development", "NW_POL_free_tree", "NW_FIN_free_tree"):
            from hoi4_checks import scenario_views

            layouts = scenario_views(
                tree_id, tree, {k: focuses[k] for k in actual}, positions
            )
        else:
            layouts = [
                (
                    "default",
                    {
                        atom(val(f, "id")): positions[atom(val(f, "id"))]
                        for f in vals(tree, "focus")
                    },
                )
            ]
        reported = set()
        for case, layout in layouts:
            scan.seen["layouts"] += 1
            if tree_id in ("NW_SOV_tree", "NW_generic_development", "NW_POL_free_tree", "NW_FIN_free_tree"):
                check(
                    f"{tree_id} {case}: New Russia visibility",
                    set(actual).intersection(layout)
                    == (set(contracts) if case.split("/")[0] == "civil_war" else set()),
                )
                if tree_id == "NW_SOV_tree":
                    post = case in ("republic", "communes")
                    check(
                        f"{case}: Russia route roots",
                        ("NW_RP_recovery" in layout) == post
                        and ("NW_SOV_winter_palace" in layout) != post,
                    )
                    check(
                        f"{case}: hidden communes",
                        ("NW_RP_rad_ana_mandates" in layout) == (case == "communes"),
                    )
            occupied = {}
            for focus_id, coordinates in layout.items():
                other = occupied.get(coordinates)
                if other and (other, focus_id) not in reported:
                    reported.add((other, focus_id))
                    warnings.append(
                        {
                            "tree": tree_id,
                            "kind": "same resolved position",
                            "view": case,
                            "focuses": [other, focus_id],
                            "position": coordinates,
                        }
                    )
                occupied[coordinates] = focus_id

    check(
        "generic_focus restored",
        "generic_focus" in trees and "liberty_ethos" in focuses,
    )
    check(
        "only NW generic is default",
        [tree_id for tree_id, tree in trees.items() if val(tree, "default") == "yes"]
        == ["NW_generic_development"],
    )

    protected = {
        "NW_SOV_succession_memorandum": "NW_SOV_medical_council",
        "NW_SOV_russian_crossroads": "NW_SOV_succession_memorandum",
        "NW_SOV_mobilisation_depots": "NW_SOV_eastern_audit",
    }
    protected.update(
        {
            "NW_SOV_" + branch + "_long_final": "NW_SOV_" + branch + "_long_17"
            for branch in ("kirill", "black")
        }
    )
    # The owner's postwar redesign replaced the old SR, Menshevik and Bolshevik chains.
    for branch in ("sr", "menshevik", "bolshevik"):
        check(
            "obsolete republican political chain removed: " + branch,
            not any(
                focus_id.startswith("NW_SOV_" + branch + "_long_")
                for focus_id in focuses
            ),
        )
    for obsolete in ("NW_SOV_constituent_rolls", "NW_SOV_republican_congress"):
        check("obsolete republican focus removed: " + obsolete, obsolete not in focuses)

    for focus_id, expected in protected.items():
        actual = [
            vals(block, "focus")
            for block in vals(focuses.get(focus_id, []), "prerequisite")
        ]
        check(focus_id + ": approved prerequisite retained", actual == [[expected]])

    states = list((MOD / "history/states").glob("*.txt"))
    check("1081 state files present", len(states) == 1081)

    for folder, width, height in [("", 82, 52), ("medium", 41, 26), ("small", 10, 7)]:
        for name in ("NW_POLISH_KINGDOM", "NW_FINNISH_DUCHY", "FIN_democratic"):
            path = MOD / "gfx/flags" / folder / (name + ".tga")
            header = path.read_bytes()[:18]
            check(
                (folder or "large")
                + "/"
                + name
                + ": uncompressed truecolor TGA and size",
                header[2] == 2
                and int.from_bytes(header[12:14], "little") == width
                and int.from_bytes(header[14:16], "little") == height,
            )

    localisation_files = sorted((MOD / "localisation").rglob("*.yml"))
    localisation_keys = {}
    key_pattern = re.compile(r"^\s+([^\s:#]+):\d*\s")
    for path in localisation_files:
        raw = path.read_bytes()
        check(
            path.relative_to(MOD).as_posix() + ": UTF-8 BOM",
            raw.startswith(b"\xef\xbb\xbf"),
        )
        text = raw.decode("utf-8-sig")
        scan.naming(path, text)
        language = "english" if "english" in path.parts else "russian"
        check(
            path.relative_to(MOD).as_posix() + ": language header",
            text.startswith("l_" + language + ":"),
        )

        for line_number, line in enumerate(text.splitlines(), 1):
            match = key_pattern.match(line)
            if not match:
                if line.strip() and not line.lstrip().startswith(("#", "l_")):
                    scan.errors.append(
                        f"{path.name}:{line_number}: expected localisation key"
                    )
                continue
            value = re.fullmatch(r'"(.*?)"\s*(?:#.*)?', line[match.end() :].strip())
            if not value:
                scan.errors.append(f"{path.name}:{line_number}: missing string quotes")
            if language != "russian":
                continue
            key = match.group(1)
            # Russian cg_16b uses hoi_16tooltip3.fnt without the Latin fallback.
            if value:
                for glyph, replacement in (("−", "-"), ("•", "·")):
                    if glyph in value[1]:
                        scan.errors.append(
                            f"{path.name}:{line_number}: {key}: Russian tooltip font lacks "
                            f"U+{ord(glyph):04X} ({glyph}), use {replacement!r}"
                        )
            if key in localisation_keys:
                scan.errors.append(
                    f"{path.name}:{line_number}: duplicate {key} also in {localisation_keys[key]}"
                )
                warnings.append(
                    {
                        "kind": "duplicate localisation key",
                        "key": key,
                        "first": localisation_keys[key],
                        "again": f"{path.relative_to(MOD).as_posix()}:{line_number}",
                    }
                )
            else:
                localisation_keys[key] = (
                    f"{path.relative_to(MOD).as_posix()}:{line_number}"
                )

    scan.finish(localisation_keys)
    return {
        "game_executed": False,
        "passed_checks": len(checks) + scan.passed,
        "focus_count": len(focuses),
        "trees": {tree_id: len(vals(tree, "focus")) for tree_id, tree in trees.items()},
        "state_count": len(states),
        "localisation_files": len(localisation_files),
        "localisation_keys": len(localisation_keys),
        "warnings": warnings,
        "limitations": [
            "Static source check only; this is not a rendered HOI4 view or engine run.",
            "DLC equipment behavior still requires a clean in-game matrix test.",
        ],
        "counts": dict(scan.seen),
        "links": {k: len(v) for k, v in scan.links.items()},
    }


def regression_suites(scan):
    results = {}
    env = dict(os.environ)
    if scan.game:
        env["HOI4_GAME_PATH"] = str(scan.game)
    env.pop("PYTHONOPTIMIZE", None)
    for name in (
        "test_cw_annexation",
        "test_civil_war_prealpha",
        "test_crowns",
        "validate_ger_parliament",
        "test_validator",
    ):
        run = subprocess.run(
            [sys.executable, "-B", str(MOD / "tools" / (name + ".py"))],
            cwd=MOD,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
        count = re.search(r"Ran (\d+) tests?", run.stdout)
        skip = re.search(r"skipped=(\d+)", run.stdout)
        results[name] = {
            "success": run.returncode == 0,
            "skipped": int(skip[1]) if skip else 0,
        }
        if count:
            results[name]["tests"] = int(count[1])
        if run.returncode:
            scan.errors.append(f"{name} failed\n{run.stdout[-2800:]}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--game",
        type=Path,
        default=Path(
            os.environ.get(
                "HOI4_GAME_PATH",
                Path.home() / ".local/share/Steam/steamapps/common/Hearts of Iron IV",
            )
        ),
    )
    parser.add_argument(
        "--reference",
        action="store_true",
        help="compare parser against ten groups of vanilla files",
    )
    parser.add_argument(
        "--static-only", action="store_true", help="skip regression suites"
    )
    parser.add_argument(
        "--log", type=Path, help="group a previous engine error.log separately"
    )
    args = parser.parse_args()
    scan = Scan(MOD, args.game if (args.game / "common").is_dir() else None)
    if scan.game is None:
        scan.warnings.append({"kind": "vanilla path unavailable, some tests may skip"})
    report = {"game_executed": False, "warnings": scan.warnings}
    for path in scripts(MOD):
        try:
            scan.file(path)
        except (ValueError, TypeError, AttributeError, RecursionError) as exc:
            scan.errors.append(f"{path.relative_to(MOD)}: malformed structure: {exc}")
    try:
        report.update(validate(scan))
    except Exception:
        scan.errors.append(traceback.format_exc(limit=3))
    if not args.static_only:
        report["regression"] = regression_suites(scan)
    if args.reference:
        from hoi4_checks import reference_scan

        if not scan.game:
            scan.errors.append("--reference requires --game or HOI4_GAME_PATH")
        else:
            report["vanilla_reference"] = reference_scan(scan.game)
            if any(not item["files"] for item in report["vanilla_reference"].values()):
                scan.errors.append("incomplete reference installation")
    if args.log:
        from collections import Counter

        lines = Counter(
            re.sub(r"^\[[^]]*\]\[[^]]*\]:\s*", "", line).strip()
            for line in args.log.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
        )
        report["external_log"] = {
            "source": str(args.log),
            "lines": sum(lines.values()),
            "distinct": len(lines),
            "most_common": lines.most_common(12),
            "nw": {
                k: v
                for k, v in lines.most_common()
                if re.search(r"(?i)\bnw(?:\d+)?_", k)
            },
        }
    report["errors"] = scan.errors
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(scan.errors))


if __name__ == "__main__":
    sys.exit(main())
