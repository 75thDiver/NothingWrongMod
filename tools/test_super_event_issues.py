"""Guard the common newspaper queue, flags, music and Russian type."""
import os
from pathlib import Path
from unittest import TestCase

from pdx_source import atom, parse, val, vals, walk
from preview_super_event_fonts import ROOT, all_editions


def nodes(path):
    return parse((ROOT / path).read_text(encoding="utf-8-sig"))


class Newspaper(TestCase):
    def test_every_close_hands_back_to_the_queue(self):
        for name in ("dispatch", "super_events", "kirill_super_events", "black_regency", "alexei_super_event"):
            controllers = val(nodes(f"common/scripted_guis/nw_{name}.txt"), "scripted_gui")
            for controller in controllers:
                with self.subTest(controller=controller.key):
                    self.assertEqual(val(controller.value, "context_type"), "player_context")
                    for action in val(controller.value, "effects"):
                        self.assertEqual(val(action.value, "nw_dispatch_next"), "yes")
                        self.assertTrue(vals(action.value, "clr_country_flag"))
        for file, effect in (("dispatch", "nw_dispatch_next"), ("kirill_super_events", "nw_kir_show_next")):
            queue = val(nodes(f"common/scripted_effects/nw_{file}.txt"), effect)
            for block in vals(queue, "if"):
                self.assertEqual(val(val(block, "limit"), "nw_press_free"), "yes")
        lock = nodes("common/scripted_triggers/nw_super_events.txt")
        self.assertEqual({n.value for n in walk(lock) if n.key == "has_country_flag"}, {
            "nw_dispatch_open", "nw_kir_showing", "nw_cw_super_event_visible",
            "nw_alexei_tsar_lives_visible", "nw_republic_victory_visible"})

    def test_dispatch_pairs_and_kirill_photos(self):
        for name, prefix, count in (("dispatch", "nw_plate_", 14), ("kirill_super_events", "print_", 9)):
            window = val(val(nodes(f"interface/nw_{name}.gui"), "guiTypes"), "containerWindowType")
            icons = {atom(val(n.value, "name")) for n in walk(window) if n.key == "iconType"}
            group = val(nodes(f"common/scripted_guis/nw_{name}.txt"), "scripted_gui")[0].value
            tests = val(group, "triggers")
            pictures = {i for i in icons if i.startswith(prefix)}
            self.assertEqual(len(pictures), count)
            for key in pictures:
                flag = val(val(tests, key + "_visible"), "has_country_flag")
                if name == "dispatch":
                    emblem = key.replace("nw_plate_", "nw_emblem_")
                    self.assertIn(emblem, icons)
                    self.assertEqual(val(val(tests, emblem + "_visible"), "has_country_flag"), key)
                    self.assertEqual(flag, key)
                else:
                    self.assertEqual(flag, key.replace("print_", "nw_kir_news_") + "_visible")

    def test_news_music(self):
        songs = {atom(val(song, "name")): atom(val(song, "file"))
                 for path in (ROOT / "music").glob("nw_*.asset") for song in vals(nodes(path), "music")}
        sources = ["common/scripted_effects/nw_dispatch.txt", "common/scripted_effects/nw_kirill_super_events.txt",
                   "events/nw_sov_civil_war_super_event.txt", "events/nw_alexei_route.txt"]
        cues = [atom(n.value) for source in sources for n in walk(nodes(source)) if n.key == "scoped_play_song"]
        self.assertEqual(len(cues), 27)
        for cue in set(cues):
            with (ROOT / "music" / songs[cue]).open("rb") as stream:
                self.assertIn(b"\x01vorbis", stream.read(80))
        entries = vals(nodes("music/nw_dispatch_songs.txt"), "music")
        self.assertCountEqual([atom(val(e, "song")) for e in entries],
                              [name for name in cues if name.startswith("nw_dispatch_")])
        for entry in entries:
            self.assertEqual(val(val(entry, "chance"), "factor"), "0")

    def test_full_russian_copy(self):
        root = Path(os.environ.get("HOI4_GAME_PATH", ""))
        if not (root / "interface/core.gfx").exists():
            self.skipTest("Set HOI4_GAME_PATH for the base game font atlases")
        pages = all_editions(root)
        self.assertEqual(len(pages), 27)
        for name, blocks in pages.items():
            self.assertEqual(len(blocks), 6, name)
            self.assertTrue(all(b["text_height"] <= b["max_height"] for b in blocks), name)


    def test_only_the_last_front_publishes_its_victory(self):
        hooks = val(nodes("common/on_actions/nw_ger_september.txt"), "on_actions")
        daily = val(val(hooks, "on_daily"), "effect")
        victory, = [n.value for n in walk(daily) if n.key == "if" and val(n.value, "nwa_victory")]
        limit = val(victory, "limit")
        self.assertEqual(set(vals(limit, "has_global_flag")), {"nw_september_war", "nw_september_lines"})
        self.assertEqual(val(limit, "has_country_flag"), "nwb_belligerent")
        self.assertEqual(val(limit, "has_capitulated"), "no")
        other = val(val(limit, "NOT"), "any_other_country")
        self.assertEqual(val(other, "has_country_flag"), "nwb_belligerent")
        self.assertEqual(val(other, "has_capitulated"), "no")
        dispatch = nodes("common/scripted_effects/nw_dispatch.txt")
        clear = [a.key for a in victory].index("nwb_end_front")
        close = val(val(val(val(nodes("common/scripted_guis/nw_dispatch.txt"), "scripted_gui"),
                            "nw_dispatch"), "effects"), "nw_dispatch_close_click")
        review, = [n.value for branch in vals(close, "if") for n in branch if n.key == "country_event"]
        self.assertEqual(val(review, "id"), "nwsept.211")
        self.assertIn("nw_press_review_pending", [a.value for a in walk(close) if a.key == "clr_country_flag"])
        sides = ("court", "kpd", "dnvp", "union", "spd", "council")
        review_limit, = [val(b, "limit") for b in vals(close, "if") if val(b, "country_event")]
        self.assertEqual(val(review_limit, "has_country_flag"), "nw_press_review_pending")
        self.assertCountEqual(vals(val(review_limit, "OR"), "has_country_flag"), ["nw_plate_" + s for s in sides])
        for side in sides:
            issue = "nw_bulletin_" + side
            self.assertEqual([a.value for a in walk(hooks) if a.key == issue], ["yes"])
            branch, = [a.value for a in victory[:clear] if a.key in ("if", "else_if") and val(a.value, issue)]
            self.assertEqual(val(val(branch, "limit"), "has_country_flag"), "nwb_front_" + side)
            pending, = vals(branch, "if")
            self.assertEqual(val(val(pending, "limit"), "is_ai"), "no")
            self.assertEqual(val(pending, "set_country_flag"), "nw_press_review_pending")
            viewers = val(val(dispatch, issue), "every_country")
            self.assertEqual(val(val(viewers, "limit"), "is_ai"), "no")
            self.assertEqual(val(viewers, "set_country_flag"), "nw_wait_" + side)
            self.assertEqual(val(viewers, "nw_dispatch_next"), "yes")
            self.assertIn("nw_plate_" + side, vals(close, "clr_country_flag"))
            sprites = val(nodes("interface/nw_dispatch.gfx"), "spriteTypes")
            sprite, = [e for e in vals(sprites, "spriteType") if atom(val(e, "name")) == "GFX_nw_plate_" + side]
            picture = ROOT / atom(val(sprite, "texturefile"))
            header = picture.read_bytes()[:20]
            self.assertEqual(header[:4], b"DDS ")
            self.assertEqual(int.from_bytes(header[12:16], "little"), 287)
            self.assertEqual(int.from_bytes(header[16:20], "little"), 462)

    def test_german_editions_have_their_own_photograph_and_flag(self):
        flags = {"gcw": "GER_neutrality", "court": "NW_GER_CONSTITUTION", "kpd": "NW_GER_SOCIALIST",
                 "dnvp": "NW_GER_DIRECTORATE", "union": "NW_GER_UNION",
                 "spd": "NW_GER_REPUBLIC", "council": "NW_GER_COUNCILS"}
        sprites = {atom(val(entry, "name")): atom(val(entry, "texturefile"))
                   for path in ("interface/nw_press.gfx", "interface/nw_dispatch.gfx")
                   for entry in vals(val(nodes(path), "spriteTypes"), "spriteType")}
        window = val(val(nodes("interface/nw_dispatch.gui"), "guiTypes"), "containerWindowType")
        icons = {atom(val(e, "name")): atom(val(e, "spriteType")) for e in vals(window, "iconType")}
        effects = nodes("common/scripted_effects/nw_dispatch.txt")
        queue = val(effects, "nw_dispatch_next")
        pictures = set()
        for side, flag in flags.items():
            with self.subTest(side=side):
                wait, plate = "nw_wait_" + side, "nw_plate_" + side
                option, = [n.value for n in walk(queue) if n.key in ("if", "else_if")
                           and val(val(n.value, "limit", []), "has_country_flag") == wait]
                self.assertEqual(val(option, "clr_country_flag"), wait)
                self.assertCountEqual(vals(option, "set_country_flag"), [plate, "nw_dispatch_open"])
                cue = "nw_dispatch_" + side
                self.assertEqual([atom(v) for v in vals(option, "scoped_play_song")], [cue])
                asset, = [e for e in vals(nodes("music/nw_dispatch.asset"), "music")
                          if atom(val(e, "name")) == cue]
                self.assertEqual(atom(val(asset, "file")), cue + ".ogg")
                self.assertGreater(float(val(asset, "volume")), 0)
                emblem = sprites[icons["nw_emblem_" + side]]
                self.assertEqual(emblem, f"gfx/flags/{flag}.tga")
                self.assertTrue((ROOT / emblem).is_file())
                pictures.add((ROOT / sprites[icons[plate]]).read_bytes())
        self.assertEqual(len(pictures), len(flags))
