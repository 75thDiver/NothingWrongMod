# Иконки общего древа «Новая Россия»

25 ноября 2026 года, ветка `Linux-agent`.

Обновлено 26 иконок из 32. Для 22 фокусов назначены тематические спрайты установленной HOI4. Четыре сюжетные иллюстрации созданы для Общероссийского революционного съезда, Народной армии, «Единым фронтом!» и «Победа — только начало». Для «Единым фронтом!» использована композиция присланного плаката В. Б. Пинчука с общим кулаком и отступающим противником. В адаптации показаны флаги Российской Республики, УНДР и БНР. [Карточка плаката в НЭБ](https://rusneb.ru/catalog/000200_000018_RU_NLR_bibl_2086212/).

Игровые назначения находятся в `common/national_focus/nw_new_russia_joint.txt`. Новые спрайты объявлены в `interface/nw_new_russia_story_icons.gfx`, текстуры DDS 100 × 88 лежат в `gfx/interface/goals/`. Доступен [предпросмотр в игровом размере](previews/new_russia_story_icons.png).

Флаг Богемии и Моравии из присланного файла установлен для `CZE` и `CZE_neutrality` в трёх размерах. Присланный PNG удалён из DESIGN после конвертации. [Сведения об исходнике](source_assets/bohemia_moravia/SELECTION.md).

Валидатор выполнил 3115 проверок и выдал те же 30 предупреждений, что до изменений. Все 32 назначения иконок разрешаются в существующие текстуры. В файле древа изменены только поля `icon`. Проверены размеры всех шести флагов. HOI4 не запускалась.

| Фокус | Спрайт |
|---|---|
| Единый оперативный план | `GFX_focus_generic_army_doctrines_2` |
| Полевые узлы связи | `GFX_focus_generic_radio_communication` |
| Штабы народного ополчения | `GFX_focus_generic_military_academy` |
| Лазареты и санитарные эшелоны | `GFX_focus_generic_field_hostpital` |
| Единый рубеж | `GFX_goal_generic_fortify_city` |
| Революционные бригады | `GFX_focus_generic_army_attack` |
| Заказы без границ | `GFX_focus_generic_industry_investment` |
| Русско-Белорусская линия | `GFX_focus_CZE_second_fortification_program` |
| Рельсы, связывающие фронты | `GFX_focus_generic_railroad` |
| Всё для фронта! Всё для победы! | `GFX_focus_generic_supply_line` |
| Фокус на сепаратистов | `GFX_goal_generic_military_sphere` |
| Земства вместо приказов | `GFX_focus_generic_worker_administration` |
| Временный координационный совет | `GFX_focus_generic_conference` |
| Власть без единого дворца | `GFX_focus_generic_workers` |
| Третейские комиссии | `GFX_focus_AUS_lawmaking_leniency` |
| Положение о гражданских свободах | `GFX_focus_ROM_pass_a_new_constitution` |
| Земельный вопрос не терпит отлагательства | `GFX_focus_generic_land_redistribution` |
| Рабочие артели снабжения | `GFX_focus_generic_worker_expansion` |
| Газеты со всех фронтов | `GFX_focus_generic_printing_press` |
| Завершить распределение производств | `GFX_focus_generic_industry_3` |
| Порядок вместо расправ | `GFX_focus_generic_world_peace` |
| Общероссийский революционный съезд | `GFX_goal_nw_nr_congress` |
| Народная армия | `GFX_goal_nw_nr_people_army` |
| Единым фронтом! | `GFX_goal_nw_nr_united_front_poster` |
| Договор свободных областей | `GFX_focus_generic_diplomatic_treaty` |
| Победа — только начало | `GFX_goal_nw_nr_victory` |

## Плакатная версия и новые портреты

«Единым фронтом!» перерисован со штриховкой и широкими тенями в духе плаката Пинчука. У всех трёх союзников фуражки с красным околышем, включая солдата под российским флагом.

Портреты Алексея II и Вильгельма II перерисованы по действующим портретам. Манера живописи сверена с портретом Саида Алим-хана, фон взят за образец из `DESIGN/source_assets/portrait_standard/background.png`. Исходники сохранены рядом с фоном, игровые DDS 156 × 210 установлены в `gfx/leaders/NW/`. Правило добавлено в [гайд по генерации](HOI4_ICON_GENERATION_GUIDE.md).

[Предпросмотр портретов и иконки](previews/nw_painted_leaders_and_front.png). Валидатор прошёл 3115 проверок с 30 прежними предупреждениями. Игровой запуск не выполнялся.

Нижняя красная полоса российского флага получила видимый край ткани. Просветы под ним прозрачны. Обновлены игровая текстура и оба предпросмотра.
