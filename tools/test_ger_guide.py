"""Regression checks for the politics tab and the two ballots."""
from collections import Counter
import re
import struct
import unittest

from pdx_source import atom, parse, val, vals, walk
from validate_ger_parliament import ROOT, read


class GermanGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gui = val(parse(read("interface/nw_ger_guide.gui")), "guiTypes")
        cls.modal = next(w for w in vals(gui, "containerWindowType") if atom(val(w, "name")) == "nwgr_modal")
        cls.labels = {atom(val(t, "name")): t for t in vals(cls.modal, "instantTextboxType")}
        cls.book = val(val(parse(read("common/scripted_guis/nw_ger_guide.txt")), "scripted_gui"), "nwgr_book")
        cls.loc = {}
        for file in ("guide", "parliament", "bund"):
            text = read("localisation/russian/nw_ger_" + file + "_l_russian.yml")
            cls.loc.update(re.findall(r'^ (\w[\w.]*):0 "(.*)"', text, re.M))
        cls.pages = {}
        for e in val(cls.book, "effects"):
            if not val(e.value, "set_variable"):
                continue
            params = {n.key: int(n.value) for n in walk(e.value) if n.key in ("nwgr_path", "nwgr_count")}
            if "nwgr_path" not in params:
                continue
            key = e.key.removesuffix("_click")
            for page in range(1, params["nwgr_count"] + 1):
                cls.pages[params["nwgr_path"], page] = cls.loc[f"{key}_{page}"]

    def test_book_fits_and_captions_are_centred(self):
        self.assertEqual(len({p for p, _ in self.pages}), 17)
        self.assertEqual(atom(val(self.modal, "orientation")), "center")
        self.assertEqual(atom(val(self.modal, "origo")), "center")
        for width, height in ((1280, 768), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440)):
            for axis, dim, screen in (("x", "width", width), ("y", "height", height)):
                margin = (screen - int(val(val(self.modal, "size"), dim))) / 2
                self.assertGreaterEqual(margin, abs(int(val(val(self.modal, "position"), axis))))
        icons = {atom(val(t, "name")): t for t in vals(self.modal, "iconType")}
        frame = val(icons["frame"], "position")
        split = next(val(t, "position") for t in vals(self.modal, "containerWindowType")
                     if atom(val(t, "name")) == "steps")
        self.assertLessEqual(int(val(frame, "y")) + 260, int(val(split, "y")))
        portraits = [val(t, "position") for k, t in icons.items() if k.endswith("_face") or k == "nwgr_uspd_alt"]
        centres = {int(val(t, "x")) + 78 for t in portraits}
        self.assertEqual(len(centres), 1)
        for k in ("nwgr_leader",):
            label = self.labels[k]
            self.assertEqual(val(label, "format"), "center")
            self.assertEqual(int(val(val(label, "position"), "x")) + int(val(label, "maxWidth")) / 2, next(iter(centres)))
            self.assertLess(int(val(val(label, "position"), "y")) + int(val(label, "maxHeight")),
                            int(val(split, "y")))
        for text in self.pages.values():
            self.assertLessEqual(len(text.split(r"\n")), 9)
            self.assertNotRegex(text, r"НННП|СДПГ|КПГ|[•›‹]|\w\?\w")

    def test_path_flags_share_the_same_state_and_fit_each_button(self):
        icons = {atom(val(t, "name")): t for t in vals(self.modal, "iconType")}
        buttons = {atom(val(t, "name")): t for t in vals(self.modal, "buttonType")}
        art = val(parse(read("interface/nw_ger_guide.gfx")), "spriteTypes")
        textures = {atom(val(t, "name")): atom(val(t, "texturefile")) for t in vals(art, "spriteType")}
        routes = [k.removesuffix("_flag") for k in icons if k.endswith("_flag")]
        self.assertEqual(len(routes), 17)
        for route in routes:
            with self.subTest(route=route):
                page, mini = icons[route + "_flag"], icons[route + "_mini"]
                button, label = buttons[route], self.labels[route + "_label"]
                self.assertEqual(atom(val(label, "text")), route)
                self.assertEqual(atom(val(button, "quadTextureSprite")), "GFX_sort_button_202x29_button")
                flag = atom(val(page, "spriteType"))
                card = atom(val(mini, "spriteType"))
                self.assertEqual(card, flag.replace("_flag_", "_card_"))
                self.assertEqual(textures[card], textures[flag].replace("_page.", "_card."))
                for sprite, size in ((flag, (280, 178)), (card, (210, 134))):
                    with (ROOT / textures[sprite]).open("rb") as src:
                        header = src.read(20)
                    self.assertEqual(header[:4], b"DDS ")
                    self.assertEqual(struct.unpack_from("<II", header, 12), size[::-1])
                for widget in (label, mini, page):
                    self.assertEqual(val(widget, "alwaysTransparent"), "yes")
                x, y = (int(val(val(button, "position"), axis)) for axis in ("x", "y"))
                mx, my = (int(val(val(mini, "position"), axis)) for axis in ("x", "y"))
                scale = float(val(mini, "scale"))
                self.assertGreaterEqual(mx, x)
                self.assertGreaterEqual(my, y)
                self.assertLessEqual(my + 134 * scale, y + 29)
                self.assertLessEqual(mx + 210 * scale, int(val(val(label, "position"), "x")))
                self.assertLessEqual(int(val(val(label, "position"), "x")) + int(val(label, "maxWidth")), x + 202)
                self.assertEqual(int(val(val(page, "position"), "y")) + 89,
                                 int(val(val(icons[route + "_face"], "position"), "y")) + 105)
                tip = self.loc.get("nwgr_tip" + route.removeprefix("nwgr_"), "")
                if "£" in tip:
                    self.assertIn("£" + card + "£", tip)

    def test_hover_graphics_are_loaded_by_the_guide(self):
        # Sprites used only by the Reichstag stay unloaded on a fresh game.
        sprites = {atom(val(t, "spriteType")) for t in vals(self.modal, "iconType")}
        for key, label in self.labels.items():
            if key.startswith(("nwgr_ref_", "nwgr_alt_")):
                tip = self.loc[atom(val(label, "pdx_tooltip"))]
                face, flag = re.findall(r"£(GFX_\w+)£", tip)
                self.assertFalse(face.endswith("_face"), key)
                self.assertIn(face, sprites, key)
                self.assertIn(flag, sprites, key)

    def test_portrait_and_flag_share_a_baseline(self):
        art = val(parse(read("interface/nw_ger_guide.gfx")), "spriteTypes")
        textures = {atom(val(t, "name")): atom(val(t, "texturefile")) for t in vals(art, "spriteType")}
        for key, tip in self.loc.items():
            if not key.startswith("nwgr_tip") or "£" not in tip:
                continue
            with self.subTest(party=key):
                face, flag = re.findall(r"£(GFX_\w+)£", tip)
                for name, width in ((face, 100), (flag, 210)):
                    with (ROOT / textures[name]).open("rb") as src:
                        header = src.read(20)
                    self.assertEqual(struct.unpack_from("<II", header, 12), (134, width))

    def test_links_follow_the_yellow_terms(self):
        zones = Counter()
        for key, label in self.labels.items():
            if not key.startswith("nwgr_ref_"):
                continue
            route, page, line, _ = map(int, key.split("_")[2:])
            visible = val(val(self.book, "triggers"), key + "_visible")
            self.assertEqual({n.key: int(n.value) for n in walk(visible) if n.key.startswith("nwgr_")},
                             {"nwgr_path": route, "nwgr_page": page})
            tip = self.loc[atom(val(label, "pdx_tooltip"))]
            self.assertNotIn("$", tip)  # pdx_tooltip leaves nested localisation keys literal
            self.assertGreater(len(tip), 100)
            self.assertTrue(tip.startswith("§Y"))
            self.assertRegex(tip, r"£GFX_\w+£ +£GFX_nwgr_card_\w+£")
            self.assertNotRegex(tip, r"\w\?\w")
            y = int(val(val(label, "position"), "y"))
            self.assertEqual(y, int(val(val(self.labels["nwgr_text"], "position"), "y")) + 18 * line)
            zones[route, page, line] += 1
        for (route, page), text in self.pages.items():
            for n, line in enumerate(text.split(r"\n")):
                self.assertEqual(line.count("§Y"), zones.pop((route, page, n), 0), line)
        self.assertFalse(zones)

    def test_uspd_portrait_fallback_also_applies_to_hover(self):
        self.assertIn("GFX_nwgr_uspd_alt", self.loc["nwgr_tipuspd_alt"])
        alt = [k for k in self.labels if k.startswith("nwgr_alt_")]
        self.assertEqual(len(alt), 2)
        for k in alt:
            main = k.replace("nwgr_alt_", "nwgr_ref_")
            for axis in ("x", "y"):
                self.assertEqual(val(val(self.labels[k], "position"), axis),
                                 val(val(self.labels[main], "position"), axis))
            triggers = val(self.book, "triggers")
            self.assertEqual(atom(val(val(triggers, main + "_visible"), "has_dlc")), "Gotterdammerung")
            self.assertEqual(atom(val(val(val(triggers, k + "_visible"), "NOT"), "has_dlc")), "Gotterdammerung")

    def test_congress_ballots(self):
        events = vals(parse(read("events/nw_ger_september.txt")), "country_event")
        choices = []
        for here, other in (("nwsept.212", "nwsept.214"), ("nwsept.214", "nwsept.212")):
            event = next(e for e in events if val(e, "id") == here)
            options = vals(event, "option")
            self.assertEqual(len(options), 4)
            self.assertEqual(val(val(options[-1], "country_event"), "id"), other)
            self.assertNotRegex(self.loc[val(options[-1], "name")], r"[?‹›]")
            for opt in options[:-1]:
                choices.append(val(val(opt, "set_variable"), "nwb_allegiance"))
                self.assertEqual(val(val(opt, "country_event"), "id"), "nwsept.206")
        self.assertCountEqual(choices, ["1", "2", "12", "13", "14", "16"])

    def test_orders_wait_for_participants(self):
        breakup = val(parse(read("common/scripted_effects/nw_ger_september.txt")), "nwb_breakup")
        orders, = [event.value for event in walk(breakup)
                   if event.key == "country_event" and val(event.value, "id") == "nwsept.215"]
        self.assertEqual(val(orders, "days"), "1")
        self.assertFalse(any(n.key == "transfer_units_fraction" for n in walk(breakup)))
        events = vals(parse(read("events/nw_ger_september.txt")), "country_event")
        day_two = val(next(e for e in events if val(e, "id") == "nwsept.215"), "immediate")
        self.assertEqual(val(day_two, "clr_country_flag"), "nwb_field_orders")
        guards = val(val(day_two, "if"), "limit")
        self.assertIn("nwb_field_orders", vals(guards, "has_country_flag"))
        self.assertEqual(val(guards, "tag"), "GER")
        self.assertEqual(val(guards, "has_capitulated"), "no")
        transfer, cabinet = [node.value for node in walk(day_two) if node.key == "transfer_units_fraction"]
        self.assertEqual(val(cabinet, "army_ratio"), "0.667")
        self.assertEqual(val(cabinet, "stockpile_ratio"), "0.667")
        self.assertEqual(val(cabinet, "navy_ratio"), "1")
        self.assertEqual(val(cabinet, "air_ratio"), "1")
        self.assertEqual(val(val(cabinet, "keep_unit_leaders_trigger"), "always"), "yes")
        self.assertEqual(val(transfer, "army_ratio"), "var:nwb_ratio")
        self.assertEqual(val(transfer, "navy_ratio"), "0")
        self.assertEqual(val(transfer, "air_ratio"), "0")
        self.assertEqual(val(val(transfer, "keep_unit_leaders_trigger"), "always"), "yes")
