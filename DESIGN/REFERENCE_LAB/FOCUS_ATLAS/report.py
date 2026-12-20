"""Document a verified build and pin the examples to source coordinates."""

from lookup import connect
from build import DB
from pathlib import Path
import sys, json


def report(root):
    c = connect(root / DB)
    proof = {x["p"]: x for x in json.loads((root / "coverage.json").read_text())}
    out = [
        "# Состав проверенной библиотеки",
        "",
        "Числа относятся к объявлениям в файлах. Одинаковые ID из разных источников сохранены раздельно. Повторное подключение одной ветки к пяти деревьям даёт пять размещений одного определения. Столбец «Панели» учитывает непрерывные фокусы. Столбец «Общие вне схем» включает определения, которые анализатор не привязал к конкретному дереву. Они доступны в отдельных подборках.",
        "",
        "| Код | Источник | Древа | Панели | Фокусы | События | Решения | Эффекты | Триггеры | Дней за единицу | Общие вне схем | Без X/Y |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    warnings = []
    sums = {}
    cuts = 0
    empty = 0
    discounts = 0
    for p, title, raw in c.execute("select p,title,info from project order by rowid"):
        cfg = json.loads(raw)
        q = proof[p]
        stats = dict(
            c.execute("select kind,count(*) from tree where p=? group by kind", (p,))
        )
        href = (
            "https://github.com/" + cfg["github"] + "/tree/" + cfg["hash"]
            if cfg["github"]
            else (
                "https://steamcommunity.com/sharedfiles/filedetails/?id="
                + str(cfg["workshop"])
                if cfg["workshop"]
                else ""
            )
        )
        out.append(
            "| "
            + " | ".join(
                str(v)
                for v in [
                    p,
                    "[" + title + "](" + href + ")" if href else title,
                    stats.get("focus_tree", 0),
                    stats.get("continuous_focus_palette", 0),
                    *[q.get(k, 0) for k in ("F", "E", "D", "S", "T")],
                    cfg["days"],
                    q.get("loose", 0),
                    q.get("noXY", 0),
                ]
            )
            + " |"
        )
        for k, v in cfg["count"].items():
            sums[k] = sums.get(k, 0) + v
        for path, e in q["brace"]:
            warnings.append(f"- {p} · `{path}` · {e}")
        cuts += cfg["topics"].get("предел обхода", 0)
        empty += q["F"] - q["named"]
        discounts += q["discounts"]
    out.extend(
        [
            "",
            "## Что проверено",
            "",
            f'В базе {sums["F"]} фокусов и {sums["E"]} событий. Диапазон каждого из этих блоков сопоставлен с исходным файлом. При независимом подсчёте нашлись дополнительные списки фокусов внутри скидок на длительность ({discounts}). В число фокусов они не входят.',
            f'В {sums["models"]} файлах XML описаны {sums["placed"]} размещений. Для {sums["noXY"]} из них не удалось однозначно определить координаты. У {empty} фокусов не подставился заголовок. Сохраняется ID.',
            f"Для {cuts} определений остановлен автоматический поиск дальних дипломатических последствий по лимиту глубины или объёма. Эти карточки отмечены тегом «предел обхода». Исходные вызовы остаются доступны.",
            "",
            "## Места для ручной проверки",
            "",
            "Строки, где парсер встретил несбалансированные скобки в файлах фокусов или событий. Возможны тестовые куски, синтаксис модификации и ошибки разбора. Из этой отметки нельзя делать вывод о вылете игры.",
            "",
            *warnings,
        ]
    )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(report(Path(sys.argv[1])), end="")
