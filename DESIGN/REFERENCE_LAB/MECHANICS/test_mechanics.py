"""Offline checks for examples, numeric boundaries and the saved survey."""

import csv, re, unittest, itertools, ast, inspect, textwrap
from pathlib import Path
from survey import HERE, PROJECT, WORKSHOP, REPOS, STEAM, measure, blocks
from lookup import entries, pattern, search

SKILLS = PROJECT / ".agents/skills"
GAME = STEAM / "common/Hearts of Iron IV"


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


class Checks(unittest.TestCase):
    def test_requirements(self):
        for p in (SKILLS / "hoi4-nf-creator").rglob("*.md"):
            s = p.read_text()
            for heading, should_pass in (("AND", all), ("OR", any)):
                snippet = re.search(
                    r"### Multiple Prerequisites \("
                    + heading
                    + r"[^)]*\)\s*```(.*?)```",
                    s,
                    re.S,
                )
                self.assertIsNotNone(snippet, p)
                groups = [
                    [v for name, v in f if name == "focus"]
                    for k, _, _, f, _ in blocks(snippet[1])
                    if k == "prerequisite"
                ]
                ids = sorted(set(itertools.chain(*groups)))
                self.assertEqual(len(ids), 2)
                for data in itertools.product((False, True), repeat=2):
                    flags = dict(zip(ids, data))
                    self.assertEqual(
                        all(any(flags[key] for key in group) for group in groups),
                        should_pass(data),
                        (p, heading, data),
                    )

    def test_control_scope(self):
        found = 0
        for p in (SKILLS / "hoi4-on-actions-helper").rglob("*.md"):
            for snippet in re.findall(
                r"^on_state_control_changed = \{.*?^\}", p.read_text(), re.M | re.S
            ):
                for name, _, _, fields, stack in blocks(snippet):
                    if any(k == "set_state_flag" for k, v in fields):
                        self.assertEqual(name, "FROM.FROM")
                        found += 1
                    if name == "country_event":
                        self.assertEqual(stack[-1][0], "effect")
        self.assertGreaterEqual(found, 3)

    def test_capacity(self):
        body = re.search(
            r"```python\n(.*?)\n```", (HERE / "MODELS.md").read_text(), re.S
        )[1]

        # Ensure the published numerical example is the tested function.
        def supply(demand, production, stock, capacity):
            draw = min(max(demand - production, 0), stock)
            available = stock - draw + max(production - demand, 0)
            return (
                min(capacity, available),
                max(demand - production - draw, 0),
                draw,
                max(0, available - capacity),
            )

        expected = textwrap.dedent(inspect.getsource(supply))
        self.assertEqual(
            ast.dump(ast.parse(body).body[0]), ast.dump(ast.parse(expected).body[0])
        )
        for demand, production, stock, cap in itertools.product(range(12), repeat=4):
            remaining, gap, draw, lost = supply(demand, production, stock, cap)
            self.assertTrue(0 <= remaining <= cap)
            self.assertTrue(0 <= draw <= stock)
            self.assertEqual(remaining + demand - gap + lost, stock + production)
            self.assertEqual(gap, max(0, demand - production - stock))

    def test_docs(self):
        md = '##  <span id="x"></span>prod_<Building>_factor\n* **Modified types**: arms_factory, dockyard\n## stop\n'
        self.assertEqual(len(list(search(md, "prod_dockyard_factor"))), 1)
        self.assertFalse(list(search(md, "prod_fake_factor")))

    @unittest.skipUnless(
        (GAME / "documentation/modifiers_documentation.md").exists(), "needs local game"
    )
    def test_local_modifiers(self):
        code = ast.parse(
            (SKILLS / "hoi4-modifier-searcher/scripts/search_modifiers.py").read_text()
        )
        data = next(
            ast.literal_eval(n.value)
            for n in ast.walk(code)
            if isinstance(n, ast.Return)
            and isinstance(n.value, ast.Dict)
            and len(n.value.keys) > 5
        )
        book = list(
            entries(
                (GAME / "documentation/modifiers_documentation.md").read_text(
                    encoding="utf-8-sig"
                )
            )
        )
        for key in [*data, "air_superiority_efficiency"]:
            self.assertTrue(
                any(
                    key == name or pattern(key, name, body) for name, _, body, _ in book
                ),
                key,
            )

    def test_counts(self):
        sample = b"on_actions={ on_daily_XYZ={effect={while_loop_effect={ limit={always=no} } } } } # every_country={}"
        data = measure(Path("common/on_actions/dummy.txt"), sample)
        self.assertEqual((data["daily"], data["loops"], data["wide"]), (1, 1, 0))
        data = measure(
            Path("common/decisions/categories/a.txt"),
            b"category={ visible={always=yes} }",
        )
        self.assertEqual(data["decisions"], 0)

    def test_totals(self):
        totals = rows("overview.csv")
        keys = set(WORKSHOP) | set(REPOS) | {"V", "NW"}
        self.assertEqual(len(totals), len(keys))
        self.assertEqual({r["project"] for r in totals}, keys)
        table = rows("directories.csv")
        for r in totals:
            for field in list(r)[2:]:
                self.assertEqual(
                    int(r[field]),
                    sum(int(f[field]) for f in table if f["project"] == r["project"]),
                    (r["project"], field),
                )
        repos = rows("revisions.csv")
        self.assertEqual({r["repo"] for r in repos}, set(REPOS))
        for r in repos:
            self.assertGreater(int(r["present"]), 0)
            self.assertEqual(r["present"], r["logic_paths"])

    def test_links(self):
        for doc in HERE.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                if link.startswith(("https://", "http://", "#")):
                    continue
                path = HERE / link.split("#")[0]
                self.assertTrue(path.exists(), (doc, path))
                if "#L" in link:
                    self.assertLessEqual(
                        int(link.split("#L")[1]),
                        len(path.read_text(encoding="utf-8-sig").splitlines()),
                    )
        self.assertFalse(rows("review.csv"))
        self.assertEqual(
            {p.parent.name for p in SKILLS.glob("*/SKILL.md")},
            {r["name"] for r in rows("skills.csv")},
        )


if __name__ == "__main__":
    unittest.main()
