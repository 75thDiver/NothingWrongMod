"""Offline regression tests. Run here with python -m unittest -v."""

import unittest
from readers import parse, links
from model import analyse, trees, positions, days, unpack
from lookup import connect


def node(key, x=0, y=0, via="", req=None, ex=None, kind="focus"):
    return dict(
        i=key,
        head=key,
        x=str(x),
        y=str(y),
        rel=via,
        req=req or [],
        ex=ex or [],
        kind=kind,
        t="",
        path="test",
        off=[],
    )


class Blocks(unittest.TestCase):
    def test_comments_options(self):
        root, bad = parse(
            'country_event = { id=x.1 # }\n option={ name="a#1" } option = { name=b FROM={country_event = { id=x.2 days=2 }} } }'
        )
        self.assertFalse(bad)
        opts = root.c[0].fields("option")
        self.assertEqual([x.get("name") for x in opts], ["a#1", "b"])
        self.assertEqual(
            list(links(root.c[0], {}))[0][:5],
            ["event", "x.2", "option b", "option/FROM", "days=2"],
        )

    def test_phases(self):
        root, bad = parse(
            "focus={select_effect={country_event=a.1} completion_reward={effect_tooltip={country_event=a.2} hidden_effect={country_event=a.3}}}"
        )
        self.assertFalse(bad)
        l = list(links(root.c[0], {}))
        self.assertEqual([u[5] for u in l], [0, 1, 0])
        self.assertEqual(l[0][2], "select_effect")

    def test_branch(self):
        f = {
            1: node("a"),
            2: node("b", -2, 1, "a", [["a"]], ["c"]),
            3: node("c", 2, 1, "a", [["a"]], ["b"]),
            4: node("d", 2, 1, "b", [["b", "c"]]),
            5: node("e", 2, 1, "d", [["a"], ["d"]]),
        }
        g = dict(analyse(f, "focus_tree"))
        self.assertIn("сходятся", g[1]["flags"])
        self.assertIn("обходной вход", g[4]["roles"])
        self.assertNotIn("сборка", g[4]["roles"])
        self.assertIn("сборка", g[5]["roles"])
        self.assertEqual(g[4]["x"], 0)

    def test_anchors_and_missing(self):
        f = {
            1: node("x", via="y"),
            2: node("y", via="x"),
            3: node("z", via="absent"),
            4: node("w", x="", y=7),
        }
        xy = positions(f)[1]
        self.assertIsNone(xy[1][0])
        self.assertIsNone(xy[3][0])
        self.assertEqual(xy[4][:2], (0, 7))

    def test_shared(self):
        f = {
            1: node("a", kind="shared_focus"),
            2: node("b", req=[["a"]], kind="joint_focus"),
            3: node("unused", kind="shared_focus"),
        }
        view = list(
            trees(f, [(8, "first", "test", {"kind": "focus_tree", "shared": ["a"]})])
        )
        self.assertEqual(view[0][4], [1, 2])
        self.assertEqual(view[1][3], "loose")

    def test_cost(self):
        self.assertEqual([days("9", k) for k in (7, 5, 1)], [63, 45, 9])
        self.assertIsNone(days("@x", 7))


class Edition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.c = connect()
        except SystemExit:
            raise unittest.SkipTest("Нужен локальный атлас")

    @classmethod
    def tearDownClass(cls):
        cls.c.close()

    def obj(self, p, i, k="F"):
        r = self.c.execute(
            "select detail from record where p=? and k=? and i=?", (p, k, i)
        ).fetchone()
        self.assertIsNotNone(r, i)
        return unpack(r[0])

    def test_variants(self):
        self.assertEqual(
            [len(self.obj(p, "GER_anschluss")[1]["req"][0]) for p in ("V", "RT56")],
            [2, 1],
        )

    def test_kings(self):
        self.assertTrue(
            any(
                v[0] == "create_faction_from_template" and not v[5]
                for v in self.obj("KRG", "BEL_create_benesam_faction", "S")[3]
            )
        )
        self.assertIn(
            "uncomplete_national_focus", self.obj("KRG", "belgium_events.110", "E")[2]
        )

    def test_elections(self):
        self.assertEqual(
            [
                (v[1], v[2])
                for v in self.obj("RT56", "AUS_begin_election_campaigns")[3]
                if v[0] == "event"
            ],
            [
                ("austria.19", "select_effect"),
                ("austria.48", "select_effect"),
                ("austria.47", "completion_reward"),
            ],
        )

    def test_italy(self):
        j = self.obj("YUG", "better_yugo.108", "E")
        self.assertTrue(j[1]["repeat"])
        self.assertEqual(
            {v[1] for v in j[3] if v[0] == "event"},
            {"better_yugo.109", "better_yugo.110"},
        )

    def test_hungary(self):
        x = self.obj("HUN", "HUN_export_economy")
        self.assertEqual([len(g) for g in x[1]["req"]], [1, 2])
        self.assertTrue(
            any(
                l[0] == "reduce_focus_completion_cost"
                for l in self.obj("HUN", "HUN_agricultural_modernization")[3]
            )
        )

    def test_routing(self):
        self.assertTrue(
            any(x[0] == "load_focus_tree" for x in self.obj("KX", "KRBAT.51", "E")[3])
        )
        self.assertIn(
            "check_variable",
            self.obj("MD", "nationalist_monarchists_are_in_power", "T")[2],
        )
        self.assertIn(
            "Super_Event_Visible", self.obj("KX", "Pax_Super_Event_Window", "G")[2]
        )
        self.assertIn(
            "super_events_off_flag",
            self.obj("TFR", "FAF_third_european_war_super_event", "G")[2],
        )


if __name__ == "__main__":
    unittest.main()
