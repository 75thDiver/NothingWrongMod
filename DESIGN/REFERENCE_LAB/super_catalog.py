"""Index KX/TFR presentation bindings. Does not infer whether an event fires."""

from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import csv
from atlas import STEAM, IDS, blocks, first, textof


def flags(s, prefix):
    return {
        v
        for _, _, _, f, _ in blocks(s)
        for k, v in f
        if k in (prefix + "_country_flag", prefix + "_global_flag") and v
    }


def catalog(key, root):
    kx = key == "KX"
    pre = "PB" if kx else "TFR"
    sg = "PB_super_events" if kx else "TFR_super_events"

    def read(rel):
        return textof((root / rel).read_bytes())

    gui = read(f"common/scripted_guis/{sg}.txt")
    loc = read(f"common/scripted_localisation/{pre}_Super_Event_Scripted_Loc.txt")
    ui = read(f"interface/{pre}_Super_Events.gui")
    gfx = read(f"interface/{pre}_Super_Events.gfx")
    if not kx:
        gfx += "\n" + read("interface/TFR_gangsters.gfx")
    sprites = defaultdict(set)
    for k, i, j, f, s in blocks(gfx):
        path = first(f, "texturefile") or first(f, "textureFile")
        if path:
            sprites[first(f, "name")].add(path)
    text = defaultdict(set)
    for k, i, j, f, s in blocks(loc):
        if k == "text" and s and first(f, "localization_key"):
            for flag in flags(loc[i:j], "has"):
                text[flag].add(first(s[-1][2], "name"))
    bindings = defaultdict(list)
    for k, i, j, f, s in blocks(ui):
        if kx and k.lower() == "icontype":
            bindings[first(f, "name")].append((i, first(f, "spriteType")))
        elif not kx and k.lower() == "containerwindowtype":
            for name, _, _, child, _ in blocks(ui[i:j]):
                letter = first(f, "name").startswith("death_certificate_") and first(
                    child, "name"
                ) in {"closed_folder", "open_folder", "letter"}
                if name.lower() == "background" or letter:
                    bindings[first(f, "name")].append((i, first(child, "spriteType")))
    cleared = flags(gui, "clr")
    for k, i, j, f, s in blocks(gui):
        if kx:
            if not (k.startswith("Super_Event_Image_") and k.endswith("_visible")):
                continue
            element = k.removesuffix("_visible")
            block = gui[i:j]
            closed = cleared
        else:
            if len(s) != 1 or not first(f, "window_name"):
                continue
            element = first(f, "window_name")
            block = gui[i:j]
            closed = flags(block, "clr")
        used = flags(block, "has") - {"super_events_off_flag"}
        found = bindings[element]
        assets = sorted({p for _, sp in found for p in sprites[sp]})
        funcs = sorted({fn for flag in used for fn in text[flag]})
        yield [
            key,
            gui.count("\n", 0, i) + 1,
            element,
            " ".join(sorted(used)),
            " ".join(sorted(used - closed)),
            " ".join(funcs),
            " ".join(str(ui.count("\n", 0, o) + 1) for o, _ in found),
            " ".join(sp for o, sp in found),
            " | ".join(assets),
            " | ".join(p for p in assets if not (root / p).is_file()),
        ]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workshop", type=Path, default=STEAM / "workshop/content/394360"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.out.open("w", encoding="utf-8-sig", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            "project logic_line element read_flags not_cleared_here text_functions layout_lines sprites textures unresolved_paths".split()
        )
        for project in ("KX", "TFR"):
            w.writerows(catalog(project, args.workshop / str(IDS[project])))
