"""Keep the five hanging standards aligned with the actual bookmark selection."""
import unittest
import re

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
                self.assertTrue((ROOT / flag).is_file())
                self.assertEqual(val(banner, "alwaysTransparent"), "yes")
                centre = int(val(val(banner, "position"), "x")) + 205 * float(val(banner, "scale"))
                slot = int(val(val(row, "position"), "x")) + (index + 0.5) * pitch
                self.assertAlmostEqual(centre, slot, delta=1)
