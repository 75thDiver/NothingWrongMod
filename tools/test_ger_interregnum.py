"""The vacancy, combat and government after the war are separate phases."""
import re
import struct
import unittest

from pdx_source import atom, parse, val, vals, walk
from validate_ger_parliament import ROOT, read


def inside(nodes, key):
    return [node.value for node in walk(nodes) if node.key == key]


class GermanInterregnum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.effects = parse(read("common/scripted_effects/nw_ger_interregnum.txt"))
        cls.triggers = parse(read("common/scripted_triggers/nw_ger_interregnum.txt"))
        cls.split = parse(read("common/scripted_effects/nw_ger_september.txt"))
        cls.events = parse(read("events/nw_ger_interregnum.txt"))

    def test_vacant_throne_before_mobilisation(self):
        crisis = val(self.effects, "nwint_crisis")
        self.assertEqual(atom(val(inside(crisis, "create_country_leader")[0], "name")), "Пустой трон")
        self.assertEqual([val(e, "id") for e in inside(crisis, "news_event")], ["nwint.1"])
        self.assertEqual(val(val(self.events, "news_event"), "major"), "yes")
        self.assertEqual({val(e, "id"): val(e, "days") for e in inside(crisis, "country_event")},
                         {"nwint.2": "12", "nwint.3": "30"})
        self.assertFalse(inside(crisis, "nwb_breakup"))
        self.assertFalse(inside(crisis, "nw_bulletin_gcw"))
        self.assertEqual(inside(val(self.split, "nwb_breakup"), "nw_bulletin_gcw"), ["yes"])
        self.assertNotIn("nwb_breakup = yes", read("events/nw_ger_september.txt"))

    def test_every_contender_has_one_camp(self):
        groups = {"crown": {"court", "north", "westarp"},
                  "workers": {"kpd", "spd", "council"},
                  "right": {"union", "dnvp"},
                  "constitution": {"nlp", "farm", "centre", "christ"},
                  "republic": {"nation", "peace", "fvp"}}
        for name, members in groups.items():
            f = inside(val(self.triggers, "nwint_" + name), "has_country_flag")
            self.assertCountEqual(f, ["nwb_front_" + k for k in members])
        offers = set(re.findall(r"^\s*id = NW_DE_war_(\w+)_armistice\s*$",
                                read("common/national_focus/nw_ger.txt"), re.M))
        self.assertEqual(offers, set.union(*groups.values()) - groups["crown"])
        wars = val(self.split, "nwb_front_wars")
        self.assertTrue(any(val(n, "is_in_faction_with") == "event_target:nwc_first"
                            for n in inside(wars, "NOT")))

    def test_royal_congress_waits_for_a_motion(self):
        convene = val(self.effects, "nwint_call_congress")
        self.assertEqual(val(val(convene, "country_event"), "id"), "nwint.20")
        self.assertFalse(inside(convene, "nwint_break_bloc"))
        count = val(self.effects, "nwint_congress_count")
        for arm in count:
            self.assertIn("nwint_signed", inside(val(arm.value, "limit"), "has_country_flag"))
        self.assertEqual(val(val(val(self.effects, "nwint_table_motion"), "every_other_country"),
                             "country_event")[0].value, "nwint.21")
        self.assertEqual(len(inside(count, "nwint_demobilise")), 1)

    def test_conscripts_are_removed_without_disbanding_regulars(self):
        levies = parse(read("common/scripted_effects/nw_ger_volunteers.txt"))
        locked = {atom(val(t, "name")) for t in inside(levies, "division_template")
                  if isinstance(t, list) and val(t, "is_locked") == "yes"}
        self.assertEqual(locked, {"Kriegsaufgebot", "Freiwilligen-Infanterie"})
        cleanup = inside(val(levies, "nwint_demobilise"), "delete_unit_template_and_units")
        self.assertEqual({atom(val(t, "division_template")) for t in cleanup}, locked)
        for stage, number in ((0, 2), (3, 1), (7, 1), (8, 1)):
            self.assertEqual(len(inside(val(levies, f"nwint_levy_{stage}"), "create_unit")), number)
        end = val(parse(read("common/scripted_effects/nw_ger_fronts.txt")), "nwb_end_front")
        self.assertEqual(val(end, "nwint_demobilise"), "yes")
        self.assertEqual(val(val(self.effects, "nwint_fall"), "nwint_demobilise"), "yes")

    def test_dispatch_picture_and_close(self):
        art = val(parse(read("interface/nw_dispatch.gfx")), "spriteTypes")
        plate, = [e for e in vals(art, "spriteType") if atom(val(e, "name")) == "GFX_nw_plate_gcw"]
        picture = ROOT / atom(val(plate, "texturefile"))
        data = picture.read_bytes()
        self.assertEqual(data[:4], b"DDS ")
        self.assertEqual(struct.unpack_from("<II", data, 12), (287, 462))
        loc = read("common/scripted_localisation/nw_dispatch.txt")
        lang = read("localisation/russian/nw_ger_interregnum_l_russian.yml")
        for field in ("Place", "Headline", "Story", "Close", "Quote", "Credit"):
            self.assertIn("nw_dispatch_gcw_" + field, loc)
            self.assertIn("nw_dispatch_gcw_" + field + ":0", lang)
        ui = parse(read("common/scripted_guis/nw_dispatch.txt"))
        close = inside(ui, "nw_dispatch_close_click")[0]
        self.assertIn("nw_plate_gcw", vals(close, "clr_country_flag"))
        self.assertEqual(val(close, "nw_dispatch_next"), "yes")
        self.assertIn("nwsept.208", [val(e, "id") for e in inside(close, "country_event")])

    def test_directory_and_flag_orientation(self):
        for size in ("", "medium", "small"):
            flags = ROOT / "gfx/flags" / size
            for tag in ("NW_POLISH_KINGDOM", "NW_FINNISH_DUCHY", "NWC_4", "NWC_14"):
                data = (flags / (tag + ".tga")).read_bytes()
                self.assertEqual(data[17] & 0x30, 0, tag)
            self.assertNotEqual((flags / "NW_GER_DNVP.tga").read_bytes(),
                                (flags / "NW_GER_DIRECTORATE.tga").read_bytes())
        ui = parse(read("common/scripted_guis/nw_ger_guide.txt"))
        for mode in ("peace", "war"):
            button = inside(ui, "nwgr_mode_" + mode + "_click")[0]
            self.assertEqual(inside(button, "nwgr_page"), ["1"])
            self.assertFalse(inside(button, "nwgr_path"))
        guide = read("localisation/russian/nw_ger_guide_l_russian.yml")
        pages = re.findall(r'^ nwgr_pledge_(\d+):0 "(.+)"', guide, re.M)
        self.assertEqual({int(n) for n, _ in pages}, set(range(1, 11)))
        for _, body in pages:
            self.assertLessEqual(len(body.split(r"\n")), 9)
