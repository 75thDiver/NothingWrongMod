# Nothing Wrong · Исходники и практика моддинга HOI4

**19 декабря 2026 года.** Справочник для проектирования механик и поиска работающих примеров. Главные ориентиры — установленная HOI4 1.20.2.1, Kaiserredux, The Great War Redux и The Road to 56. Предложения для Nothing Wrong не меняют утверждённые решения проекта.

| Что требуется | Где искать |
|---|---|
| Спроектировать ветку, изучить фокус до конца и сравнить форму разных путей | [Атлас по исходникам](FOCUS_ATLAS/README.md) · [Разборы развилок](FOCUS_ATLAS/WORKBOOK.md) · [Покрытие](FOCUS_ATLAS/COVERAGE.md) |
| Оценить архитектуру Nothing Wrong и риски переименования NW14 | [Аудит с диаграммой](MECHANICS/AUDIT.md) |
| Изучить производство, запасы, логистику, исследования, ИИ и внешние исходники | [Второй обзор и все пакеты](MECHANICS/README.md) · [Механики](MECHANICS/MODELS.md) |
| Проверить исправления навыков, требования фокусов и области on_actions | [Повторный аудит навыков](MECHANICS/SKILLS.md) |
| Понять политическую развилку, реакцию другой страны, операцию или смену режима | [Четыре основных образца](CORE.md) |
| Проверить, как устроены парламент, кризис, торговля, война и передача власти | [Механики десяти других модов и дополнений](SYSTEMS.md) |
| Сравнить экраны, музыку, триггеры и порядок суперивентов | [Kaiserredux, TFR и уже действующие системы NW](SUPEREVENTS.md) |
| Найти узкую тему на Paradox Wiki | [Все 54 страницы категории Modding](WIKI.md) |
| Проверить карту, железные дороги, палитры или возможности VS Code | [Карта и HOI4 Mod Utilities](MAP.md) |
| Взять блок скрипта и подобрать контрольные случаи | [Примеры с пояснениями](PATTERNS.md) · [140 проверенных диапазонов в источниках](sources.csv) |
| Сравнить структуру каталогов и увидеть отличия от ванили | [Состав выборки и сводные таблицы](INVENTORY.md) |
| Выбрать нужный навык и понять его ограничения | [Аудит 29 исходных навыков и два новых](SKILLS.md) |
| Восстановить политическую историю конкретной страны KX | [Разбор стран](../mods/KAISERREDUX_POLITICS.md) · [Интерактивная схема](../mods/kx.html) |

## Наиболее полезные выводы

1. **Разделять причину и показ.** TGWR позволяет увидеть выгоду наступательного плана до войны. Сам срок начинается при исполнении. В KX событие съезда запускается при выборе фокуса, упоминание в награде только показывает его. В обоих случаях простой поиск имени даёт ложные повторные вызовы.
2. **Заранее определять, кому принадлежит результат.** В Millennium Dawn миссия о законе работает у многих стран, но решение об исходе принимает один распорядитель. От этого зависит, получит ли страна одну награду или несколько. Для парламента число мест, коалиция и голосование требуют разных данных.
3. **Сохранять политическое значение промедления.** У российской Думы KX досрочный ответ, пропущенный срок и исчезновение основания дают разные последствия. В TNO у страны есть время поправить бюджет до кризиса. В CWIC для восстановления требуется серия улучшений.
4. **Выбирать объём заимствования по задаче.** Ступеней хорватской оппозиции достаточно для небольшого конфликта. Для выбора из нескольких кабинетов полезнее расчёт EaW. Вводить полный экономический аппарат TNO ради одной временной программы избыточно.
5. **Использовать существующую очередь Кирилла при обсуждении суперивентов.** У неё есть блокировка второго показа и выбор следующей сцены. Общий экран KX уменьшает дублирование разметки, а разные варианты TFR показывают, как учитывать власть в момент события.

## Быстрый доступ к оригиналам

Все команды выполняются из корня проекта в Python 3.10+ без установки зависимостей. `sources.py` без аргументов выводит каталог. С ключом маршрута проверяет строки и контрольные суммы. `--show` выводит фактические фрагменты с диска в консоль. В репозитории сохраняются короткие примеры, указатели и собственный разбор. Для прямого доступа к другим блокам есть `atlas.py`.

```bash
D=DESIGN/REFERENCE_LAB
python -B "$D/sources.py" super_kx --show
python -B "$D/sources.py" super_tfr --show
python -B "$D/sources.py" duma --show
python -B "$D/atlas.py" --project V --id GER_anschluss --file common/national_focus/germany.txt --lines 350
python -B "$D/atlas.py" --project TGWR --refs GER_schlieffen_plan_effect
python -B "$D/atlas.py" --project TNO --id fiscal_crisis.10 --file events/TNO_Fiscal_Crisis.txt
```

`--refs` ищет буквальную строку, включая комментарии и предварительный показ. `--id` ищет определение, по умолчанию выводит первые 50 строк с указанием полной длины. Каталоги игры и Workshop можно задать через `--game` и `--workshop`. Путь до Workshop по умолчанию — `~/.local/share/Steam/steamapps/workshop/content/394360/`.

### Карточки источников

| Код | Установленный источник или репозиторий | Маршруты |
|---|---|---|
| V | HOI4, `steamapps/common/Hearts of Iron IV` | `anschluss`, `paranoia`, `front`, `federation` |
| KX | [Kaiserredux](https://steamcommunity.com/sharedfiles/filedetails/?id=2076426030) | `duma`, `partner`, `congress`, `super_kx` |
| TGWR | [The Great War Redux](https://steamcommunity.com/sharedfiles/filedetails/?id=3365515312) | `july`, `liman`, `schlieffen`, `chamber`, `demob` |
| RT56 | [The Road to 56](https://steamcommunity.com/sharedfiles/filedetails/?id=820260968) | `india`, `chart` |
| TNO | [The New Order](https://steamcommunity.com/sharedfiles/filedetails/?id=2438003901) | `fiscal`, `production`, `proxy`, `successor` |
| TFR | [The Fire Rises](https://steamcommunity.com/sharedfiles/filedetails/?id=3350890356) | `agenda`, `escalation`, `succession`, `super_tfr` |
| MD | [Millennium Dawn на GitHub](https://github.com/MillenniumDawn/Millennium-Dawn/tree/5a97f224bc8276d9d4e715de3eda3813ccfe07e7) | `eu`, `trade` |
| EAW | [Equestria at War](https://steamcommunity.com/sharedfiles/filedetails/?id=1826643372) | `bronzehill`, `coronation` |
| OWB | [Old World Blues](https://steamcommunity.com/sharedfiles/filedetails/?id=2265420196) | `ncr`, `revolt` |
| KR | [Kaiserreich](https://steamcommunity.com/sharedfiles/filedetails/?id=1521695605) | `cards` |
| CWIC | [Cold War Iron Curtain](https://steamcommunity.com/sharedfiles/filedetails/?id=1458561226) | `buffer`, `prc` |
| AUS | [Austria Redone](https://steamcommunity.com/sharedfiles/filedetails/?id=3628341830) | `posters` |
| CZE | [Czechoslovakia Overhaul](https://steamcommunity.com/sharedfiles/filedetails/?id=3294016634) | `minority` |
| YUG | [Yugoslavia Overhaul Revived](https://steamcommunity.com/sharedfiles/filedetails/?id=3754454429) | `croatia` |
| GUIDE, KXRU | [TFR Guide Menu](https://steamcommunity.com/sharedfiles/filedetails/?id=3495492881) и [перевод KX](https://steamcommunity.com/sharedfiles/filedetails/?id=3042419782) | `guide` |

### Обновление индексов

Анализатор увидел 67 720 файлов выбранных форматов, 214 831 определение фокусов и 168 751 определение событий. Это результат обхода текстовых файлов с вариантами, повторами и общими фокусами. Разбор причин и последствий выполнен по выборке цепочек. Числа не измеряют объём контента одной кампании. Движок, сохранения и доступность всех вариантов в игре не проверялись.

- [folders.csv](folders.csv) и [systems.csv](systems.csv) создаёт [atlas.py](atlas.py).
- [focus_delta.csv](focus_delta.csv) создаёт [focus_delta.py](focus_delta.py). Он сравнивает ID и содержание каждого фокуса с базой.
- [event_links.csv](event_links.csv) создаёт [event_links.py](event_links.py). Он отделяет прямые продолжения от предварительного показа.
- [206 записей о показе суперивентов KX и TFR](super_catalog.csv) собирает [super_catalog.py](super_catalog.py). По имени флага можно найти окно, его текстовые функции и файл иллюстрации.
- [sources.csv](sources.csv) — вручную подобранные места. [sources.py](sources.py) сообщает, если обновление изменило проверенный текст. При таком расхождении нужно заново проследить вызов по ID и проверить выводы, прежде чем менять диапазон и хеш.

Для MD переменная `MD` должна указывать на локальную копию ревизии `5a97f224bc8276d9d4e715de3eda3813ccfe07e7`. В исследовании использовались каталоги `common events history interface docs`. Копия в `/tmp/ref19/MD` временная. Просмотр отчётов и таблиц от неё не зависит. Для обновления только локальных индексов параметры `--md "$MD"` можно убрать. Полная проверка `ALL` в этом случае отдельно укажет на отсутствие MD.

```bash
D=DESIGN/REFERENCE_LAB
OUT=$(mktemp -d)
MD=/tmp/ref19/MD
python -B "$D/atlas.py" --report "$OUT" --md "$MD"
python -B "$D/focus_delta.py" --out "$OUT/focus_delta.csv" --md "$MD"
python -B "$D/event_links.py" --out "$OUT/event_links.csv" --md "$MD"
python -B "$D/super_catalog.py" --out "$OUT/super_catalog.csv"
python -B "$D/sources.py" ALL --md "$MD"
python -B "$D/test_lab.py"
```

Для сравнения только одного мода с базой достаточно `python -B "$D/atlas.py" --project KX --report "$OUT"`. Массовое обновление остальных таблиц подразумевает наличие перечисленных установок. Выходной каталог лучше держать отдельно до проверки различий. Подробные определения полей и ограничения приведены в [описании индексов](INVENTORY.md).

## Проверка среза от 19 декабря

При повторной сборке совпали все пять автоматически составленных таблиц. Контрольные суммы 140 диапазонов совпали с исходниками. Девять тестов [test_lab.py](test_lab.py) проверяют разбор скриптов, примеры кода, ссылки, индексы и привязки окон. Проверка структуры прошла для всех 31 проектных навыков.

До и после работы `python tools/validate_project.py` выдал одинаковый отчёт с 9 226 пройденными проверками. Существующие предупреждения, включая совпадения расчётных позиций фокусов, сохранились. Игра и окно предпросмотра VS Code не запускались. Карта и игровые файлы проекта не менялись.

## Флаги и совместимость сценариев

В [Pax Historia](https://www.paxhistoria.co/assets/b6d45fd9-a6b0-56ef-9859-5a276b54dfc3) встречаются пользовательские варианты знамён для альтернативной истории. Они полезны для сравнения композиций. Исторический образец проверяется по первоисточнику, игровой вариант сверяется с лором и правительством страны.

[Указатель флагов](../FLAGS_1936.csv) · [Четыре новых древа](../HARBOURS_1936.md) · [Проверка ванильных сценариев](../VANILLA_1936/README.md)
