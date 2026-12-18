"""Read the installed game documentation including typed modifier templates."""

import argparse, re
from pathlib import Path
from survey import STEAM

BOOKS = {
    "effect": "effects",
    "trigger": "triggers",
    "modifier": "modifiers",
    "variable": "dynamic_variables",
    "console": "console_commands",
}


def entries(md):
    scope = ""
    level = "###" if "## Dynamic variables for scope " in md else "##"
    headers = list(re.finditer(r"^(#{2,3})[ \t]+(.+)$", md, re.M))
    for ix, h in enumerate(headers):
        title = re.sub(r"</?span[^>]*>", "", h[2]).strip()
        if " for scope " in title:
            scope = title.split(" for scope ")[-1]
            continue
        if h[1] != level or title == "Table of Content":
            continue
        body = md[
            h.end() : headers[ix + 1].start() if ix + 1 < len(headers) else len(md)
        ]
        line = md.count("\n", 0, h.start()) + 1
        yield title, scope if level == "###" else "", body.strip(), line


def pattern(name, title, body):
    # Only expand documented, finite lists. A loose wildcard is not validation.
    if not re.search(r"<\w+>", title):
        return False
    m = re.search(r"^\* \*\*Modified types\*\*:\s*([^\n]+)", body, re.M)
    return bool(
        m and any(re.sub(r"<\w+>", t.strip(), title) == name for t in m[1].split(","))
    )


def search(md, name, partial=False):
    for title, scope, body, line in entries(md):
        if (
            name == title
            or (partial and name.lower() in title.lower())
            or pattern(name, title, body)
        ):
            yield title, scope, body, line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", choices=BOOKS)
    parser.add_argument("key")
    parser.add_argument("--contains", action="store_true")
    parser.add_argument("--game", type=Path, default=STEAM / "common/Hearts of Iron IV")
    args = parser.parse_args()
    file = args.game / "documentation" / (BOOKS[args.book] + "_documentation.md")
    found = False
    for title, scope, body, line in search(
        file.read_text(encoding="utf-8-sig"), args.key, args.contains
    ):
        found = True
        print(file.name, line, title, scope)
        if not args.contains:
            print(body)
    if not found:
        raise SystemExit(
            "Нет совпадения в этой книге. Проверить другой класс, шаблон и определения проекта."
        )


if __name__ == "__main__":
    main()
