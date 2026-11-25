# Организация файлов Nothing Wrong

Правило владельца от 25 ноября 2026 года: собственные файлы локализации и `common` получают префикс `nw_` и понятное имя по стране или системе, без номера этапа разработки. Префикс — соглашение проекта, а не требование движка HOI4. Числовые префиксы сами по себе не являются синтаксической ошибкой.

## Локализация

- `localisation/russian/nw_<система>_l_russian.yml` — собственные русские ключи.
- `localisation/english/nw_<система>_l_english.yml` — имеющиеся английские ключи.
- `localisation/<язык>/replace/nw_<система>_l_<язык>.yml` — переопределения ключей, уже присутствующих в соответствующей локализации установленной игры. Вложенный `replace` применяется по примеру Millennium Dawn; это механизм приоритета локализации, а не `replace_path` в descriptor.
- UTF-8 BOM, первая строка `l_russian:` либо `l_english:`, строки ключей с одним пробелом отступа. Имена файлов и заголовки должны соответствовать языку.
- Фокусы сгруппированы по странам: `nw_focus_sov`, `nw_focus_ger` и т. д. Generic-фокусы объединены в `nw_focus_generic`. Совместная ветка — `nw_new_russia`.
- Общие системы: `nw_events`, `nw_ideas`, `nw_decisions`, `nw_tooltips`, `nw_parties`, `nw_autonomy`, `nw_civil_war`, `nw_politics`, `nw_republic_power_balance`. Страны и географические имена — в соответствующих `nw_countries`, `nw_state_names`, `nw_victory_points`.
- Новые ключи не помещать в `replace` без причины. Уже имеющиеся ключи не переименовывать ради внешнего вида. При добавлении текста сначала найти существующий ключ и нужный тематический файл, чтобы не создавать дубликатов.
- Не создавать фиктивные переводы: в английской папке остаётся только действительно имеющийся английский текст.

## Common

Использовать `common/<тип>/nw_<страна или система>.txt`. Примеры: `national_focus/nw_sov.txt`, `scripted_effects/nw_russian_civil_war.txt`, `bop/nw_republic.txt`. Одинаковое имя в разных каталогах допустимо.

Если файл намеренно полностью заменяет ванильный файл по относительному пути, сохранить точное имя оригинала. В текущей сборке такими исключениями оставлены `common/national_focus/generic.txt`, `common/countries/colors.txt` и `common/countries/cosmetic.txt`. Не переименовывать такие файлы автоматически.

Имена определений стран указаны буквальными путями в `common/country_tags/`: после их переименования исправить именно эти ссылки. Идентификаторы деревьев, фокусов, идей, событий, теги и переменные от имён файлов не зависят; старые префиксы `NW14`, `NW20`, `nw14` в них сохранены для совместимости. Порядок исполнения эффектов не следует выводить из имени файла; при наличии переопределений отдельно учитывать порядок загрузки.

Исторические отчёты сохраняют старые пути на дату проверки. Таблица переноса: `DESIGN/FILE_REORGANISATION_MANIFEST.csv`. Актуальные инструменты используют новые пути.

## Изученные образцы

Проверены каталоги установленной HOI4, включая `localisation/russian/` и `common/national_focus/`, и публичные структуры:

- [Kaiserreich: языковые и тематические каталоги](https://github.com/Kaiserreich/Kaiserreich-HOI4/tree/master/localisation/english).
- [Kaiserredux: localisation, english и replace](https://github.com/JoeBidenWhatAreYouHiding/kx/tree/master/localisation).
- [Millennium Dawn: localisation/english](https://github.com/MillenniumDawn/Millennium-Dawn/tree/main/localisation/english) и [вложенный replace](https://github.com/MillenniumDawn/Millennium-Dawn/tree/main/localisation/english/replace).

Эти проекты используют разные соглашения; единого обязательного стандарта имён для всех модов нет. Nothing Wrong применяет выбранный владельцем `nw_`, группировку по назначению и правила формата движка.
