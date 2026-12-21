"""Artwork invariants for the German trees, independent of the installed DLC."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from unittest import TestCase

from validate_ger_parliament import ROOT, german_views, parse, read, val, vals


class GermanFocusArt(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.icons = {}
        for suffix in ("", "_bund", "_land", "_bund_joint"):
            data = parse(read(f"common/national_focus/nw_ger{suffix}.txt"))
            tree = val(data, "focus_tree")
            if not suffix:
                cls.views = german_views(tree, postwar=True)
            entries = vals(tree, "focus") if tree else vals(data, "joint_focus")
            cls.icons.update({val(f, "id"): val(f, "icon") for f in entries})

    def test_artwork_is_not_reused_within_germany(self):
        sprites = {}
        for filename in ("nw_congress", "nw_ger_paths", "nw_reichspakt"):
            definitions = val(parse(read(f"interface/{filename}.gfx")), "spriteTypes")
            for sprite in vals(definitions, "spriteType"):
                name = val(sprite, "name").strip('"')
                sprites[name] = Path(val(sprite, "texturefile").strip('"'))
        used = {}
        for key, name in self.icons.items():
            if not name.startswith("GFX_goal_nw_"):
                continue
            self.assertEqual(sprites[name], sprites[name + "_shine"])
            texture = (ROOT / sprites[name]).read_bytes()
            self.assertEqual(texture[:4], b"DDS ")
            self.assertEqual(int.from_bytes(texture[12:16], "little"), 88)
            self.assertEqual(int.from_bytes(texture[16:20], "little"), 100)
            digest = sha256(texture).digest()
            self.assertNotIn(digest, used, (key, used.get(digest)))
            used[digest] = key
        registered = {s for s in sprites if s.startswith("GFX_goal_nw_ger_") and not s.endswith("_shine")}
        self.assertTrue(registered)
        self.assertFalse(registered.difference(self.icons.values()))

    def test_distinct_party_and_wartime_icons(self):
        groups = defaultdict(list)
        for key in self.icons:
            if key.startswith("NW_DE_p_"):
                groups[key.split("_")[3]].append(key)
        for route, keys in self.views.items():
            if route.startswith("front_"):
                groups[route].extend(keys)
        for route, keys in groups.items():
            with self.subTest(route=route):
                self.assertEqual(len(keys), len({self.icons[k] for k in keys}))
