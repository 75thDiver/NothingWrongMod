"""Keep the five hanging standards aligned with the actual bookmark selection."""
import re
import struct
import unittest

from pdx_source import atom, parse, val, vals
from validate_ger_parliament import ROOT, read


class CountrySelection(unittest.TestCase):
    def test_bookmark_order_and_filters(self):
        data = parse(read("common/bookmarks/the_gathering_storm.txt"))
        bookmark = val(val(data, "bookmarks"), "bookmark")
        entries = [(atom(n.key), n.value) for n in bookmark if re.fullmatch(r'"[A-Z]{3}"', n.key)]
        major = [tag for tag, block in entries if val(block, "minor") != "yes"]
        self.assertEqual(major, ["SOV", "GER", "AUS", "FRA", "ENG"])
        self.assertEqual(len(entries), len(dict(entries)))
        self.assertTrue({"ITA", "USA"}.issubset(dict(entries)))
        for key in ("sort_unplayed_first", "include_majors_in_minor_list"):
            self.assertEqual(val(bookmark, key), "no")
        self.assertEqual(val(bookmark, "scrollable_country_list"), "yes")

        art = val(parse(read("interface/nw_country_selection.gfx")), "spriteTypes")
        files = {atom(val(t, "name")): atom(val(t, "texturefile")) for t in vals(art, "spriteType")}
        gui = val(parse(read("interface/frontendgamesetupview.gui")), "guiTypes")
        screen = next(w for w in vals(gui, "containerWindowType")
                      if atom(val(w, "name")) == "gamesetup_interesting_countries_window")
        banners = [w for w in vals(screen, "iconType") if atom(val(w, "name")).startswith("nw_standard_")]
        self.assertEqual(len(banners), len(major))
        row = next(w for w in vals(screen, "containerWindowType") if atom(val(w, "name")) == "countries")
        pitch = int(val(val(val(row, "gridboxType"), "slotsize"), "width"))
        for index, (tag, banner) in enumerate(zip(major, banners)):
            with self.subTest(country=tag):
                flag = files[atom(val(banner, "spriteType"))]
                self.assertEqual(flag, f"gfx/interface/nw_selection/{tag}.dds")
                with (ROOT / flag).open("rb") as stream:
                    header = stream.read(128)
                self.assertEqual(header[:4], b"DDS ")
                height, width = struct.unpack_from("<II", header, 12)
                scale = float(val(banner, "scale"))
                self.assertGreaterEqual(width, 896)
                self.assertGreaterEqual(height, 1056)
                self.assertAlmostEqual(width * scale, 224, delta=1)
                self.assertAlmostEqual(height * scale, 264, delta=1)
                self.assertEqual(val(banner, "alwaysTransparent"), "yes")
                centre = int(val(val(banner, "position"), "x")) + width * scale / 2
                slot = int(val(val(row, "position"), "x")) + (index + 0.5) * pitch
                self.assertAlmostEqual(centre, slot, delta=1)

    def test_masked_portraits(self):
        # The small flags use the engine's original widget. Only the five
        # major countries have separate, non-interactive portrait overlays.
        gui = val(parse(read("interface/frontendgamesetupview.gui")), "guiTypes")
        windows = {atom(val(w, "name")): w for w in vals(gui, "containerWindowType")}
        mini = windows["country_entry_mini"]
        flag = next(w for w in vals(mini, "iconType") if atom(val(w, "name")) == "country_flag")
        self.assertEqual(atom(val(flag, "quadTextureSprite")), "GFX_flag_small2")

        art = val(parse(read("interface/nw_country_selection.gfx")), "spriteTypes")
        sprites = {atom(val(t, "name")): t for t in vals(art, "spriteType")}
        screen = windows["gamesetup_interesting_countries_window"]
        icons = {atom(val(w, "name")): w for w in vals(screen, "iconType")}
        paths = {
            "SOV": "NW/alexei_ii", "GER": "NW/wilhelm_ii", "AUS": "NW/franz_ferdinand",
            "FRA": "FRA/portrait_FRA_charles_maurras", "ENG": "ENG/Portrait_Britain_Stanley_Baldwin",
        }
        for tag, leader in paths.items():
            with self.subTest(country=tag):
                portrait = icons["nw_bust_" + tag]
                sprite = sprites[atom(val(portrait, "spriteType"))]
                self.assertEqual(atom(val(sprite, "texturefile")), f"gfx/leaders/{leader}.dds")
                self.assertEqual(val(portrait, "alwaysTransparent"), "yes")
                mask = atom(val(sprite, "masking_texture"))
                self.assertEqual(mask, f"gfx/interface/nw_selection/{tag}_mask.dds")
                data = (ROOT / mask).read_bytes()
                self.assertEqual(data[:4], b"DDS ")
                self.assertEqual(struct.unpack_from("<II", data, 12), (210, 156))
                self.assertEqual(struct.unpack_from("<I", data, 104)[0], 0xff000000)
                alpha = data[131::4]
                self.assertEqual(alpha[0], 0)
                self.assertEqual(alpha[90 * 156 + 78], 255)
                self.assertEqual(alpha[-1], 0)
                origin = val(icons["nw_standard_" + tag], "position")
                bust = val(portrait, "position")
                self.assertEqual(int(val(bust, "x")) + 78, int(val(origin, "x")) + 112)
                self.assertLessEqual(int(val(bust, "y")) + 210, int(val(origin, "y")) + 264)

    def test_flag_orientation(self):
        # The left edge of each source flag hangs at the top. Check the
        # coloured fields away from folds, heraldry and antialiased seams.
        for tag in ("SOV", "FRA", "GER", "AUS"):
            with self.subTest(country=tag):
                data = (ROOT / f"gfx/interface/nw_selection/{tag}.dds").read_bytes()
                height, width, pitch = struct.unpack_from("<III", data, 12)
                self.assertEqual(struct.unpack_from("<I", data, 88)[0], 24)

                def sample(x, y):
                    offset = 128 + int(height * y) * pitch + int(width * x) * 3
                    blue, green, red = data[offset:offset + 3]
                    return red, green, blue

                if tag == "SOV":
                    self.assertGreater(min(sample(.98, .98)), 230)
                    red, green, blue = sample(.98, .02)
                    self.assertTrue(red > 220 and green > 160 and blue < 90)
                elif tag == "FRA":
                    top, bottom = sample(.5, .1), sample(.5, .9)
                    self.assertGreater(top[2], top[0])
                    self.assertGreater(bottom[0], bottom[2])
                else:
                    self.assertLess(max(sample(.9, .5)), 20)
                    self.assertGreater(sample(.1, .5)[0], 180)
