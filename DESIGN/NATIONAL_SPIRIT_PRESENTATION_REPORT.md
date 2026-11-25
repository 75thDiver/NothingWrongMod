# Национальные духи: тексты и графика

Дата: 25 ноября 2026. Ветка: `Linux-agent`.

## Выполнено

- Просмотрены 349 определений идей с полем `picture`, их русские названия и описания; отдельно просмотрен общий динамический дух Новой России и региональные духи гражданской войны.
- Переписано 171 описание. Убраны служебные пояснения про переменные, бесплатные дивизии, пороги здоровья и снятие эффектов. Тексты общих политических духов описывают действующий порядок, а не обещание будущего фокуса.
- Хорошие описания стартовых стран, «Казачьей воли», «Украинского социализма», «Расколотого Дона» и сотрудничества Новой России сохранены.
- В 313 определениях назначены подходящие значки вместо общих плейсхолдеров. Все назначения перечислены ниже. Отбор ванильных ресурсов сверялся с визуальной подборкой и исходными GFX установленной игры.
- Созданы три сюжетные иллюстрации: болезнь Алексея, компромисс четырёх корон, отношения кайзера и рейхстага. Размер игровых DDS: 60 × 68, прозрачность сохранена.
- Автономия «Часть Соединённых Штатов Великой Австрии»: орёл с дугой четырёх гербов вместо флагов. Игровая текстура 35 × 35. Гербы представляют Австрию, Венгрию, Славонию и Галицию-Лодомерию.
- Оригинальные иконки Белостока, украинского социализма и динамического духа Новой России сохранены.

## Флаг CZE

Автор выбрал [второй вариант с Reddit](https://www.reddit.com/r/vexillology/comments/1thzmwe/what_if_the_czech_republic_became_a_kingdom/). Выбор записан в `DESIGN/source_assets/bohemia_moravia/SELECTION.md`. Скачивание исходника заблокировано Reddit, браузерный host недоступен. Автор согласился прислать картинку отдельным сообщением. До её получения текущие файлы CZE не заменялись. Это оставшийся пункт задачи.

## Проверки

- До и после: `python tools/validate_project.py`, 3115 успешных проверок, 30 прежних предупреждений о связях OR; новых предупреждений нет.
- Для этой правки сопоставлены резервные копии `common/ideas`: за исключением `picture`, содержимое совпадает. Награды, условия, числовые модификаторы и политическая логика не изменены.
- Все 313 новых назначений проверены по GFX и наличию текстур в моде или установленной игре.
- Наборы ключей локализации и русский UTF-8 BOM сохранены.
- Выполнена независимая литературная вычитка; семь замечаний исправлены. Сканер humanizer недоступен из-за отсутствующего `razdel`; проверка была ручной.
- Предпросмотр: `DESIGN/previews/nw_story_spirits.png`.
- HOI4 не запускалась. Статическая проверка и предпросмотр не подтверждают отображение в движке.

## Файлы текущей правки

- `common/ideas/nw_alexei.txt`
- `common/ideas/nw_development.txt`
- `common/ideas/nw_generic.txt`
- `common/ideas/nw_generic_focus_spirits.txt`
- `common/ideas/nw_mechanics.txt`
- `common/ideas/nw_russian_cw_political.txt`
- `common/ideas/nw_starting_spirits.txt`
- `common/ideas/nw_three_powers.txt`
- `localisation/russian/nw_focus_generic_l_russian.yml`
- `localisation/russian/nw_ideas_l_russian.yml`
- `interface/nw_story_spirits.gfx`
- `gfx/interface/ideas/nw_sov_fragile_sovereign.dds`
- `gfx/interface/ideas/nw_aus_federal_bargain.dds`
- `gfx/interface/ideas/nw_ger_crown_and_reichstag.dds`
- `gfx/interface/autonomy/nw_federal_part_source.png`
- `gfx/interface/autonomy/nw_federal_part_icon.dds`
- `gfx/interface/autonomy/nw_federal_part_attribution.txt`
- `DESIGN/source_assets/national_spirits/`
- `DESIGN/source_assets/bohemia_moravia/SELECTION.md`
- `DESIGN/previews/nw_story_spirits.png`
- `DESIGN/NATIONAL_SPIRIT_PRESENTATION_REPORT.md`

## Инвентаризация и назначенные ресурсы

Иконки `nw_*` — собственные. Остальные `picture` используют `GFX_idea_<picture>` из оригинальной игры; сохранённые специальные ресурсы мода указаны как есть. Устаревшие совместимые определения прежних духов Новой России не превращались в новые активные духи.

| ID | Название | Файл | picture | Текст |
|---|---|---|---|---|
| nw24_cabinet_basic | Самостоятельный круг министерств | common/ideas/nw_alexei.txt | generic_pp_unity_bonus | Переписано |
| nw24_personal_office | Коронный секретариат | common/ideas/nw_alexei.txt | generic_king_handled | Переписано |
| nw24_cabinet_office | Кабинет определённых полномочий | common/ideas/nw_alexei.txt | generic_pp_unity_bonus | Переписано |
| nw24_personal_rule | Личный мандат восстановленного государя | common/ideas/nw_alexei.txt | generic_king_handled | Переписано |
| nw24_cabinet_rule | Монархия действующего кабинета | common/ideas/nw_alexei.txt | generic_king_handled | Переписано |
| nw24_limited_rule | Распределённые обязанности короны | common/ideas/nw_alexei.txt | generic_king_handled | Переписано |
| nw24_convalescence | Щадящий режим государя | common/ideas/nw_alexei.txt | nw_sov_fragile_sovereign | Переписано |
| nw24_reform_cost | Исполнение общественного договора | common/ideas/nw_alexei.txt | generic_pp_unity_bonus | Переписано |
| nw24_dominion_compact | Финансовый компромисс с доминионами | common/ideas/nw_alexei.txt | generic_foreign_capital | Переписано |
| nw24_succession_statute | Опубликованный порядок наследования | common/ideas/nw_alexei.txt | generic_constitutional_guarantees | Переписано |
| nw24_succession_settled | Защищённая преемственность престола | common/ideas/nw_alexei.txt | generic_king_handled | Переписано |
| nw24_civil_service | Гражданская служба губерний | common/ideas/nw_alexei.txt | generic_pp_unity_bonus | Переписано |
| nw24_internal_market | Согласование губернских рынков | common/ideas/nw_alexei.txt | generic_foreign_capital | Переписано |
| nw24_public_peace | Политическое перемирие | common/ideas/nw_alexei.txt | generic_pp_unity_bonus | Переписано |
| nw14_cossack_spirit | Казачий дух | common/ideas/nw_cossack_cw.txt | HABSBURG_cavalry | Сохранено после просмотра |
| nw14_cossack_disunity | Разобщённость казачьего войска | common/ideas/nw_cossack_cw.txt | POL_disjointed_industry | Сохранено после просмотра |
| nw14_white_one_indivisible | Единая и Неделимая | common/ideas/nw_cossack_cw.txt | generic_army_war_college | Сохранено после просмотра |
| nw20_tools | Освоение производственных стандартов | common/ideas/nw_development.txt | generic_license_production | Переписано |
| nw20_contracts | Долгосрочный военный заказ | common/ideas/nw_development.txt | generic_war_preparation | Сохранено после просмотра |
| nw20_workshops | Поддержка гражданских подрядчиков | common/ideas/nw_development.txt | generic_production_bonus | Сохранено после просмотра |
| nw20_supply | Согласованный подвоз | common/ideas/nw_development.txt | generic_goods_red_bonus | Сохранено после просмотра |
| nw20_training | Практическая подготовка командиров | common/ideas/nw_development.txt | generic_war_preparation | Сохранено после просмотра |
| nw20_flight | Подготовка воздушных служб | common/ideas/nw_development.txt | generic_air_bonus | Сохранено после просмотра |
| nw20_shipbuilding | Согласованные заказы верфям | common/ideas/nw_development.txt | generic_navy_bonus | Сохранено после просмотра |
| nw21_ger_contract_coordination | Казённые заказы и военная промышленность | common/ideas/nw_development.txt | generic_war_preparation | Сохранено после просмотра |
| nw21_ger_sme_network | Сеть средних поставщиков | common/ideas/nw_development.txt | generic_license_production | Сохранено после просмотра |
| nw21_ger_mobile_reserves | Мобильный армейский резерв | common/ideas/nw_development.txt | generic_reserve_divisions | Сохранено после просмотра |
| nw21_ger_field_supply | Планомерное фронтовое снабжение | common/ideas/nw_development.txt | generic_goods_red_bonus | Сохранено после просмотра |
| nw21_ger_fleet_standards | Единые стандарты флота | common/ideas/nw_development.txt | generic_navy_bonus | Сохранено после просмотра |
| nw21_ger_air_service | Объединённая воздушная служба | common/ideas/nw_development.txt | generic_air_bonus | Сохранено после просмотра |
| nw21_sov_production_standards | Общегосударственные производственные нормы | common/ideas/nw_development.txt | generic_production_bonus | Сохранено после просмотра |
| nw21_sov_reserve_system | Система окружных резервов | common/ideas/nw_development.txt | generic_reserve_divisions | Сохранено после просмотра |
| nw21_sov_fleet_readiness | Готовность разобщённых флотов | common/ideas/nw_development.txt | generic_navy_bonus | Сохранено после просмотра |
| nw21_sov_air_service | Служба технической авиации | common/ideas/nw_development.txt | generic_air_bonus | Сохранено после просмотра |
| nw26_gen_administration | Упорядоченная администрация | common/ideas/nw_generic.txt | generic_pp_unity_bonus | Сохранено после просмотра |
| nw26_gen_local_administration | Местные административные соглашения | common/ideas/nw_generic.txt | generic_local_self_management | Сохранено после просмотра |
| nw26_gen_mass_army | Территориальный резерв | common/ideas/nw_generic.txt | generic_reserve_divisions | Сохранено после просмотра |
| nw26_gen_professional_army | Профессиональные кадры | common/ideas/nw_generic.txt | generic_army_war_college | Сохранено после просмотра |
| nw26_gen_industrial_adjustment | Производственная координация | common/ideas/nw_generic.txt | generic_production_bonus | Сохранено после просмотра |
| nw26_gen_investment_cost | Расходы местных проектов | common/ideas/nw_generic.txt | generic_foreign_capital | Сохранено после просмотра |
| nw26_gen_logistics | Согласованные перевозки | common/ideas/nw_generic.txt | generic_goods_red_bonus | Сохранено после просмотра |
| nw26_gen_flexible_navy | Прибрежное морское планирование | common/ideas/nw_generic.txt | generic_coastal_navy | Сохранено после просмотра |
| nw26_gen_large_navy | Оперативное планирование флота | common/ideas/nw_generic.txt | generic_navy_bonus | Переписано |
| nw26_gen_agency_training | Подготовка специальных служб | common/ideas/nw_generic.txt | generic_secret_police | Сохранено после просмотра |
| nw26_gen_operatives | Международные отделения | common/ideas/nw_generic.txt | generic_secret_police | Переписано |
| nw26_gen_encryption | Защищённая служебная связь | common/ideas/nw_generic.txt | generic_secret_police | Сохранено после просмотра |
| nw26_gen_decryption | Радиоаналитические группы | common/ideas/nw_generic.txt | generic_secret_police | Сохранено после просмотра |
| nw26_gen_trade_programme | Согласованные хозяйственные заказы | common/ideas/nw_generic.txt | generic_foreign_capital | Переписано |
| nw26_gen_subject_programme | Согласованная местная программа | common/ideas/nw_generic.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_a_government_without_government | Федеративное соглашение коммун | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_a_grill_in_every_home | Местные общественные службы | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_a_true_kakistocracy | Правительство покровителей | common/ideas/nw_generic_focus_spirits.txt | generic_deal_with_the_devil | Переписано |
| nwg_spirit_abolish_all_ownership | Отмена частной собственности | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_an_enlightened_centrist | Постоянные согласительные комиссии | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_anarchism | Федерация свободных коммун | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_at_any_cost | Военные нужды любой ценой | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_autarky | Стратегическая хозяйственная самостоятельность | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_bomber_produtction | Серийное производство бомбардировщиков | common/ideas/nw_generic_focus_spirits.txt | generic_air_bonus | Переписано |
| nwg_spirit_build_up_personal_wealth | Совет промышленных объединений | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_citizen_suppresion | Чрезвычайное управление | common/ideas/nw_generic_focus_spirits.txt | generic_oppression | Переписано |
| nwg_spirit_civilise_the_lesser_nations | Имперская цивилизаторская миссия | common/ideas/nw_generic_focus_spirits.txt | generic_flexible_foreign_policy | Переписано |
| nwg_spirit_class_struggle | Классовая борьба | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_collectivization_of_agriculture | Коллективизация сельского хозяйства | common/ideas/nw_generic_focus_spirits.txt | generic_agrarian_reform | Переписано |
| nwg_spirit_concessions_to_the_aristocracy | Привилегии земельной знати | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_conservatism | Конституционные консерваторы | common/ideas/nw_generic_focus_spirits.txt | generic_constitutional_guarantees | Переписано |
| nwg_spirit_defence_of_the_nation | Оборона страны | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_define_war_crimes | Особый порядок военного управления | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_deterrence | Оборона как средство сдерживания | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_devotion_to_the_state | Присяга государственной службе | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_divine_rulership | Верховенство короны | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_economy_for_the_army | Хозяйство национальной мобилизации | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_embrace_tarrifs | Умеренная таможенная защита | common/ideas/nw_generic_focus_spirits.txt | generic_foreign_capital | Переписано |
| nwg_spirit_empower_the_military | Полномочия военного кабинета | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_empower_trade_untions | Представительство профессиональных союзов | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_end_elections | Назначаемая исполнительная власть | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_enforce_loyalty | Партийное управление учреждениями | common/ideas/nw_generic_focus_spirits.txt | generic_oppression | Переписано |
| nwg_spirit_espionage_agency_developments | Служба политической информации | common/ideas/nw_generic_focus_spirits.txt | generic_secret_police | Переписано |
| nwg_spirit_expand_counter_intelligence | Контрразведывательная проверка | common/ideas/nw_generic_focus_spirits.txt | generic_secret_police | Переписано |
| nwg_spirit_expand_decryption_capabilities | Шифровальная служба | common/ideas/nw_generic_focus_spirits.txt | generic_secret_police | Переписано |
| nwg_spirit_expand_state_holdings | Расширение государственного хозяйства | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_exploit_citizens | Договор государства и деловых кругов | common/ideas/nw_generic_focus_spirits.txt | generic_deal_with_the_devil | Переписано |
| nwg_spirit_export_goods | Выход на внешние рынки | common/ideas/nw_generic_focus_spirits.txt | generic_foreign_capital | Переписано |
| nwg_spirit_family_values | Семья и местное общество | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_fascism | Движение национальной мобилизации | common/ideas/nw_generic_focus_spirits.txt | generic_fascism_drift_bonus | Переписано |
| nwg_spirit_fighter_production | Серийный выпуск истребителей | common/ideas/nw_generic_focus_spirits.txt | generic_air_bonus | Переписано |
| nwg_spirit_firearm_production | Стандарты оружейного производства | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_for_the_empire | Служба державных обязательств | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_for_the_king | Правительство при короне | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_freedom_without_democracy | Патерналистское общественное соглашение | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_grand_army | Главное военное управление | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_guide_industries | Направление промышленных вложений | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_holy_warriors | Религиозные общества государственной службы | common/ideas/nw_generic_focus_spirits.txt | generic_manpower_bonus | Переписано |
| nwg_spirit_holy_wars | Внешние связи религиозного правительства | common/ideas/nw_generic_focus_spirits.txt | generic_constitutional_guarantees | Переписано |
| nwg_spirit_hyperconservative_populism | Патерналистский порядок | common/ideas/nw_generic_focus_spirits.txt | generic_constitutional_guarantees | Переписано |
| nwg_spirit_i_just_wanna_grill | Повседневные нужды страны | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_ideological_fanaticism | Закрепить новое устройство | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_imperial_army | Армия державной политики | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_improve_quality_of_mechanized | Надёжность механизированных частей | common/ideas/nw_generic_focus_spirits.txt | generic_armor | Переписано |
| nwg_spirit_improve_quality_of_motorized | Надёжность автотранспорта | common/ideas/nw_generic_focus_spirits.txt | generic_goods_red_bonus | Переписано |
| nwg_spirit_indoctrination | Политическое воспитание | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_industrial_superpower | Координация крупной промышленности | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_intensify_exctraction | Упорядочение добывающей отрасли | common/ideas/nw_generic_focus_spirits.txt | generic_exploit_mines | Переписано |
| nwg_spirit_internationalism | Международная солидарность труда | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_kleptocratic_corporatism | Корпоративный режим | common/ideas/nw_generic_focus_spirits.txt | generic_deal_with_the_devil | Переписано |
| nwg_spirit_liberalism | Либеральная коалиция | common/ideas/nw_generic_focus_spirits.txt | generic_constitutional_guarantees | Переписано |
| nwg_spirit_man_of_the_people | Опора на местные общества | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_messenger_of_god | Религиозное обоснование власти | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_militarized_schooling | Военизированное воспитание | common/ideas/nw_generic_focus_spirits.txt | generic_army_war_college | Переписано |
| nwg_spirit_military_coup | Военный кабинет | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_military_industry_focus | Управление оборонными предприятиями | common/ideas/nw_generic_focus_spirits.txt | generic_license_production | Переписано |
| nwg_spirit_modern_serfdom | Сословные повинности | common/ideas/nw_generic_focus_spirits.txt | generic_oppression | Переписано |
| nwg_spirit_monarchism | Программа верховной короны | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_national_supremacy | Национальное превосходство | common/ideas/nw_generic_focus_spirits.txt | generic_fascism_drift_bonus | Переписано |
| nwg_spirit_national_unity | Общие государственные обязанности | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_nationalisation | Государственные хозяйственные общества | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_nationalism | Национальное единство | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_nationalize_foreign_assets | Общественное участие в предприятиях | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_neoimperialism | Программа державного восстановления | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_neutrality_focus | Политика вооружённого нейтралитета | common/ideas/nw_generic_focus_spirits.txt | generic_neutrality_drift_bonus | Переписано |
| nwg_spirit_one_faith | Место веры в общественной жизни | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_open_borders | Торговые и научные связи | common/ideas/nw_generic_focus_spirits.txt | generic_research_bonus | Переписано |
| nwg_spirit_open_market | Открытый внутренний рынок | common/ideas/nw_generic_focus_spirits.txt | generic_foreign_capital | Переписано |
| nwg_spirit_paramilitarism | Территориальная подготовка населения | common/ideas/nw_generic_focus_spirits.txt | generic_reserve_divisions | Переписано |
| nwg_spirit_partisan_defence | Защита государственных сведений | common/ideas/nw_generic_focus_spirits.txt | generic_secret_police | Переписано |
| nwg_spirit_partisanism | Оборона местных районов | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_peace_through_war | Помощь зарубежным рабочим организациям | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_peasant_militias | Крестьянские ополчения | common/ideas/nw_generic_focus_spirits.txt | generic_manpower_bonus | Переписано |
| nwg_spirit_peoples_army | Народная армия | common/ideas/nw_generic_focus_spirits.txt | generic_communist_army | Переписано |
| nwg_spirit_permanent_revolution | Перманентная революция | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_planned_economy | Государственный хозяйственный план | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_police_state | Полицейское государство | common/ideas/nw_generic_focus_spirits.txt | generic_secret_police | Переписано |
| nwg_spirit_political_commissars | Политические представители в учреждениях | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_political_correctness | Политическое единство движения | common/ideas/nw_generic_focus_spirits.txt | generic_morale_bonus | Переписано |
| nwg_spirit_president_more_like_ceo | Кабинет хозяйственных полномочных | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_private_armies | Военно-технические подрядчики | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_private_military_companies | Частные военные подрядчики | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_privatize_industries | Частные промышленные общества | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_protect_our_borders_and_only_our_borders | Собственная оборона прежде всего | common/ideas/nw_generic_focus_spirits.txt | generic_war_preparation | Переписано |
| nwg_spirit_quality | Профессиональная армия | common/ideas/nw_generic_focus_spirits.txt | generic_army_war_college | Переписано |
| nwg_spirit_quality_armor | Слаженность бронетанковых частей | common/ideas/nw_generic_focus_spirits.txt | generic_armor | Переписано |
| nwg_spirit_quantity | Массовая армия | common/ideas/nw_generic_focus_spirits.txt | generic_manpower_bonus | Переписано |
| nwg_spirit_quantity_of_armor | Массовые бронетанковые соединения | common/ideas/nw_generic_focus_spirits.txt | generic_armor | Переписано |
| nwg_spirit_racial_laws | Расовые законы | common/ideas/nw_generic_focus_spirits.txt | generic_oppression | Переписано |
| nwg_spirit_reduce_mechanized_production_costs | Серийная механизированная техника | common/ideas/nw_generic_focus_spirits.txt | generic_armor | Переписано |
| nwg_spirit_reduce_motorized_production_costs | Серийные армейские автомобили | common/ideas/nw_generic_focus_spirits.txt | generic_goods_red_bonus | Переписано |
| nwg_spirit_save_ethnic_minorities | Соглашения с национальными общинами | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_socialism_in_one_country | Социализм в собственной стране | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_socialist_science | Наука государственного плана | common/ideas/nw_generic_focus_spirits.txt | generic_research_bonus | Переписано |
| nwg_spirit_special_forces | Подготовка особых подразделений | common/ideas/nw_generic_focus_spirits.txt | generic_infantry_bonus | Переписано |
| nwg_spirit_state_sponsored_crusades | Корона и внешняя служба | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_state_welfare | Гражданская социальная помощь | common/ideas/nw_generic_focus_spirits.txt | generic_pp_unity_bonus | Переписано |
| nwg_spirit_successful_economy | Устойчивый хозяйственный рост | common/ideas/nw_generic_focus_spirits.txt | generic_production_bonus | Переписано |
| nwg_spirit_syndicalism | Синдикалистская программа | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_the_greatest_minds | Совет научных обществ | common/ideas/nw_generic_focus_spirits.txt | generic_research_bonus | Переписано |
| nwg_spirit_theocracy | Религиозно-государственное соглашение | common/ideas/nw_generic_focus_spirits.txt | generic_king_handled | Переписано |
| nwg_spirit_there_is_no_god_only_anarchism | Союз самоуправляющихся общин | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_under_god | Соглашение с религиозными учреждениями | common/ideas/nw_generic_focus_spirits.txt | generic_constitutional_guarantees | Переписано |
| nwg_spirit_whats_a_head_of_state | Съезды местного самоуправления | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nwg_spirit_workers_paradise | Система рабочего самоуправления | common/ideas/nw_generic_focus_spirits.txt | generic_communism_drift_bonus | Переписано |
| nwg_spirit_workers_rights | Трудовые соглашения | common/ideas/nw_generic_focus_spirits.txt | generic_local_self_management | Переписано |
| nw14_production | Согласованные производственные цепочки | common/ideas/nw_mechanics.txt | generic_production_bonus | Переписано |
| nw14_trade | Согласованные торговые правила | common/ideas/nw_mechanics.txt | generic_foreign_capital | Переписано |
| nw14_labour | Трудовой арбитраж | common/ideas/nw_mechanics.txt | generic_neutrality_drift_bonus | Переписано |
| nw14_discipline | Единая служебная подготовка | common/ideas/nw_mechanics.txt | generic_army_war_college | Переписано |
| nw14_agrarian | Земельное посредничество | common/ideas/nw_mechanics.txt | generic_agrarian_reform | Переписано |
| nw14_succession | Установленный порядок преемства | common/ideas/nw_mechanics.txt | generic_king_handled | Переписано |
| nw14_crown_admin | Ответственное управление короны | common/ideas/nw_mechanics.txt | generic_king_handled | Переписано |
| nw14_democratic_admin | Устоявшийся конституционный порядок | common/ideas/nw_mechanics.txt | generic_constitutional_guarantees | Переписано |
| nw14_war_supply | Чрезвычайная служба снабжения | common/ideas/nw_mechanics.txt | generic_goods_red_bonus | Переписано |
| nw14_expansion | Приоритет имперской армии | common/ideas/nw_mechanics.txt | generic_war_preparation | Переписано |
| nw14_planned | Приоритетное планирование | common/ideas/nw_mechanics.txt | generic_production_bonus | Переписано |
| nw14_propaganda | Верноподданная мобилизация | common/ideas/nw_mechanics.txt | generic_morale_bonus | Переписано |
| nw14_repression | Чрезвычайные полномочия | common/ideas/nw_mechanics.txt | generic_oppression | Переписано |
| nw14_black_admin | Кабинет защитников трона | common/ideas/nw_mechanics.txt | generic_king_handled | Переписано |
| nw14_federal_admin | Действующий федеральный договор | common/ideas/nw_mechanics.txt | generic_constitutional_guarantees | Переписано |
| nw14_deadlock | Парламентский тупик | common/ideas/nw_mechanics.txt | generic_disjointed_gov | Переписано |
| nw14_provincial_distrust | Отчуждение губерний | common/ideas/nw_mechanics.txt | generic_disjointed_gov | Переписано |
| nw14_federal_deadlock | Федеральный тупик | common/ideas/nw_mechanics.txt | generic_disjointed_gov | Переписано |
| nw14_hungarian_deadlock | Недоверие комитатов | common/ideas/nw_mechanics.txt | generic_disjointed_gov | Переписано |
| nw14_new_russia_cooperation_1 | Хрупкое согласие | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Сохранено после просмотра |
| nw14_new_russia_cooperation_2 | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw14_new_russia_cooperation_3 | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_operational_plan | Единый оперативный план | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_field_communications | Полевые узлы связи | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_hospitals | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_defence | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_production | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_production5 | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_supply | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_construction | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_political | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_resistance | Сотрудничество Новой России | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_final_offensive | Решающее наступление | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_revolutionary_front_1 | Революционные бригады | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_revolutionary_front_2 | Единый революционный фронт | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_anti_separatists | nw_nr_anti_separatists | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw_nr_united_enemies | nw_nr_united_enemies | common/ideas/nw_new_russia_cooperation.txt | generic_army_war_college | Совместимость со старыми сохранениями; отдельный дух заменён динамическим |
| nw14_blr_battle_bialystok | Битва за Белосток | common/ideas/nw_regional_cw_spirits.txt | nw14_blr_battle_bialystok | Переписано |
| nw14_ukr_socialism | Украинский социализм | common/ideas/nw_regional_cw_spirits.txt | nw14_usdrp | Сохранено после просмотра |
| nw14_dnr_cossack_will | Казачья воля | common/ideas/nw_regional_cw_spirits.txt | HABSBURG_cavalry | Сохранено после просмотра |
| nw14_don_divided_dnr | Расколотый Дон | common/ideas/nw_regional_cw_spirits.txt | HABSBURG_cavalry | Сохранено после просмотра |
| nw14_don_divided_don | Расколотый Дон | common/ideas/nw_regional_cw_spirits.txt | HABSBURG_cavalry | Сохранено после просмотра |
| nw14_don_united | Единый Дон | common/ideas/nw_regional_cw_spirits.txt | HABSBURG_cavalry | Сохранено после просмотра |
| nw14_republic_self_organisation | Республиканская самоорганизация | common/ideas/nw_russian_cw_political.txt | generic_democratic_drift_bonus | Сохранено после просмотра |
| nw14_state_military_administration | Военная администрация | common/ideas/nw_russian_cw_political.txt | generic_war_preparation | Сохранено после просмотра |
| nw14_crown_loyalty | Верность престолу | common/ideas/nw_russian_cw_political.txt | generic_king_handled | Сохранено после просмотра |
| nw14_volunteer_officers | Добровольческое офицерство | common/ideas/nw_russian_cw_political.txt | generic_army_war_college | Сохранено после просмотра |
| nw_sov_unbroken_growth | Двадцать лет промышленного роста | common/ideas/nw_starting_spirits.txt | generic_production_bonus | Сохранено после просмотра |
| nw_sov_court_government | Правительство придворных | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_sov_fragile_sovereign | Хрупкий самодержец | common/ideas/nw_starting_spirits.txt | nw_sov_fragile_sovereign | Сохранено после просмотра |
| nw_sov_restless_borderlands | Империя многих народов | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_ger_continental_workshop | Мастерская континента | common/ideas/nw_starting_spirits.txt | generic_production_bonus | Сохранено после просмотра |
| nw_ger_crown_and_reichstag | Корона и рейхстаг | common/ideas/nw_starting_spirits.txt | nw_ger_crown_and_reichstag | Сохранено после просмотра |
| nw_ger_high_seas_fleet | Флот без потолка | common/ideas/nw_starting_spirits.txt | generic_navy_bonus | Сохранено после просмотра |
| nw_aus_federal_bargain | Компромисс четырёх корон | common/ideas/nw_starting_spirits.txt | nw_aus_federal_bargain | Сохранено после просмотра |
| nw_aus_many_languages | Одна армия, много языков | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_aus_adriatic_system | Адриатическая система | common/ideas/nw_starting_spirits.txt | generic_sea_focused_navy | Сохранено после просмотра |
| nw_tur_palace_and_army | Дворец и армия | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_tur_lost_provinces | Счёт утраченных провинций | common/ideas/nw_starting_spirits.txt | generic_war_preparation | Сохранено после просмотра |
| nw_tur_german_machinery | Модернизация в кредит | common/ideas/nw_starting_spirits.txt | generic_license_production | Сохранено после просмотра |
| nw_fra_paying_bonds | Русские купоны | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_fra_revenge_without_war | Реванш без войны | common/ideas/nw_starting_spirits.txt | generic_flexible_foreign_policy | Сохранено после просмотра |
| nw_fra_leagues_and_front | Правительство Французского действия | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_eng_imperial_retreat | Сокращение обязательств | common/ideas/nw_starting_spirits.txt | generic_flexible_foreign_policy2 | Сохранено после просмотра |
| nw_eng_eastern_anchor | Восточный якорь | common/ideas/nw_starting_spirits.txt | generic_sea_focused_navy | Сохранено после просмотра |
| nw_eng_invergordon_memory | Память об Инвергордоне | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_jap_silk_crisis | Рухнувший шёлковый рынок | common/ideas/nw_starting_spirits.txt | generic_agrarian_society | Сохранено после просмотра |
| nw_jap_officers_politics | Политика молодых офицеров | common/ideas/nw_starting_spirits.txt | generic_army_war_college | Сохранено после просмотра |
| nw_jap_railway_foothold | Южно-Маньчжурская дорога | common/ideas/nw_starting_spirits.txt | generic_build_infrastructure | Сохранено после просмотра |
| nw_usa_populist_storm | Популистская буря | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_usa_oceanic_distance | За двумя океанами | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_chi_nanjing_compromise | Нанкинский компромисс | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_chi_double_patron | Помощь с оговорками | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_chi_currency_reform | Новая валюта, старые долги | common/ideas/nw_starting_spirits.txt | generic_economic_increase | Сохранено после просмотра |
| nw_raj_congress_federation | Республика договоров | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_raj_undivided_market | Общий индийский рынок | common/ideas/nw_starting_spirits.txt | generic_economic_increase | Сохранено после просмотра |
| nw_raj_communal_compromise | Хрупкое общинное согласие | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_man_two_railways | Территория совместного управления | common/ideas/nw_starting_spirits.txt | generic_build_infrastructure | Сохранено после просмотра |
| nw_man_guarded_peace | Статут кондоминиума | common/ideas/nw_starting_spirits.txt | generic_neutrality_drift_bonus | Сохранено после просмотра |
| nw_mon_russian_resident | Русский резидент | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_mon_steppe_unification | Собрать степь | common/ideas/nw_starting_spirits.txt | generic_morale_bonus | Сохранено после просмотра |
| nw_sik_sponsored_independence | Независимость под покровительством | common/ideas/nw_starting_spirits.txt | generic_deal_with_the_devil2 | Сохранено после просмотра |
| nw_sik_oasis_politics | Политика оазисов | common/ideas/nw_starting_spirits.txt | generic_local_self_management | Сохранено после просмотра |
| nw_tib_regency | Время регентства | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_tib_indian_guarantee | Южная опора | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_brm_unfinished_independence | Независимость без передышки | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_shx_provincial_bargain | Хозяйство Янь Сишаня | common/ideas/nw_starting_spirits.txt | generic_production_bonus | Сохранено после просмотра |
| nw_xsm_provincial_bargain | Договор с ма-кликой | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_yun_provincial_bargain | Провинция за горами | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_gxc_provincial_bargain | Армия гуансийской клики | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_sri_neapolitan_councils | Советы Неаполя | common/ideas/nw_starting_spirits.txt | generic_local_self_management | Сохранено после просмотра |
| nw_sri_agrarian_south | Наследство юга | common/ideas/nw_starting_spirits.txt | generic_agrarian_society | Сохранено после просмотра |
| nw_sri_revolutionary_beacon | Маяк без Интернационала | common/ideas/nw_starting_spirits.txt | generic_communism_drift_bonus | Сохранено после просмотра |
| nw_spm_parliamentary_refuge | Республика после поражения | common/ideas/nw_starting_spirits.txt | generic_pp_unity_bonus | Сохранено после просмотра |
| nw_spm_french_shelter | Под французской гарантией | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_lbv_viennese_settlement | Республика под венским надзором | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_pap_temporal_power | Возвращение светской власти | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_mlt_order_state | Орден на острове | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_gre_overextended_victory | Цена Великой идеи | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_gre_island_lifelines | Островные линии снабжения | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_bul_committee_state | Государство воевод | common/ideas/nw_starting_spirits.txt | generic_army_war_college | Сохранено после просмотра |
| nw_bul_third_war_defeat | После Третьей Балканской | common/ideas/nw_starting_spirits.txt | generic_army_problems | Сохранено после просмотра |
| nw_rom_legionary_regime | Легионерская власть | common/ideas/nw_starting_spirits.txt | generic_morale_bonus | Сохранено после просмотра |
| nw_rom_oil_diplomacy | Нефть Плоешти | common/ideas/nw_starting_spirits.txt | generic_exploit_mines | Сохранено после просмотра |
| nw_ser_defeated_kingdom | Королевство под надзором | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_ser_underground_networks | Подполье после поражения | common/ideas/nw_starting_spirits.txt | generic_secret_police | Сохранено после просмотра |
| nw_alb_habsburg_credit | Венский кредит | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_mnt_small_crown | Малая корона между соседями | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_mac_unrecognized_republic | Республика без признания | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_str_straits_republic | Государство у Проливов | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_str_greek_proxy | Греческое прокси-государство | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_egy_nile_kingdom | Нильская держава | common/ideas/nw_starting_spirits.txt | generic_agrarian_reform | Сохранено после просмотра |
| nw_egy_southern_and_western_unrest | За пределами долины | common/ideas/nw_starting_spirits.txt | generic_disjointed_gov | Сохранено после просмотра |
| nw_egy_empire_of_the_nile | Империя Нила | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_irq_mosul_question | Мосульский вопрос | common/ideas/nw_starting_spirits.txt | generic_exploit_mines | Сохранено после просмотра |
| nw_syr_french_supervision | Французский надзор | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_leb_coastal_compromise | Прибрежный компромисс | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_jor_two_banks | Эмират двух берегов | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_sau_conquered_hejaz | Неджд и Хиджаз | common/ideas/nw_starting_spirits.txt | generic_king_handled | Сохранено после просмотра |
| nw_oma_emirate_compact | Соглашение эмиратов | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_oma_union_against_saud | Единение против гнёта Саудов | common/ideas/nw_starting_spirits.txt | generic_morale_bonus | Сохранено после просмотра |
| nw_yem_republican_union | Собрать Йемен | common/ideas/nw_starting_spirits.txt | generic_pp_unity_bonus | Сохранено после просмотра |
| nw_kur_persian_connection | Персидская опора | common/ideas/nw_starting_spirits.txt | generic_deal_with_the_devil2 | Сохранено после просмотра |
| nw_per_spheres_and_reform | Реформы между сферами | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_ire_thirty_two_counties | Тридцать два графства | common/ideas/nw_starting_spirits.txt | generic_morale_bonus | Сохранено после просмотра |
| nw_can_formal_dominion | Корона без подчинения | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_ast_formal_dominion | Ответственность за южные моря | common/ideas/nw_starting_spirits.txt | generic_sea_focused_navy | Сохранено после просмотра |
| nw_nzl_formal_dominion | За пределами прежних гарантий | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_saf_republic_outside_union | Республика вне унии | common/ideas/nw_starting_spirits.txt | generic_pp_unity_bonus | Сохранено после просмотра |
| nw_pua_peoples_union | Союз общин | common/ideas/nw_starting_spirits.txt | generic_local_self_management | Сохранено после просмотра |
| nw_pua_colonial_economy | Хозяйство колониального вывоза | common/ideas/nw_starting_spirits.txt | generic_exploit_mines | Сохранено после просмотра |
| nw_lag_joint_interest | Порт общих интересов | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_sie_new_patron | Новый покровитель | common/ideas/nw_starting_spirits.txt | generic_deal_with_the_devil2 | Сохранено после просмотра |
| nw_gam_new_patron | Новый покровитель | common/ideas/nw_starting_spirits.txt | generic_deal_with_the_devil2 | Сохранено после просмотра |
| nw_por_african_extension | Расширенные африканские владения | common/ideas/nw_starting_spirits.txt | generic_build_infrastructure | Сохранено после просмотра |
| nw_eth_red_sea_window | Окно к Красному морю | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_eth_ogaden_truce | Перемирие в Огадене | common/ideas/nw_starting_spirits.txt | generic_neutrality_drift_bonus | Сохранено после просмотра |
| nw_som_coastal_republic | Республика побережья | common/ideas/nw_starting_spirits.txt | generic_coastal_navy | Сохранено после просмотра |
| nw_bel_congo_pressure | Конго среди чужих интересов | common/ideas/nw_starting_spirits.txt | generic_exploit_mines | Сохранено после просмотра |
| nw_hol_eastern_trade | Восточная торговля под давлением | common/ideas/nw_starting_spirits.txt | generic_foreign_capital | Сохранено после просмотра |
| nw_phi_uncertain_transition | Независимость в чужой гонке | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_mal_singapore_hub | Сингапурский узел | common/ideas/nw_starting_spirits.txt | generic_navy_bonus | Сохранено после просмотра |
| nw_ins_indian_example | Индийский пример | common/ideas/nw_starting_spirits.txt | generic_democratic_drift_bonus | Сохранено после просмотра |
| nw_afg_northern_giant | У границы империи | common/ideas/nw_starting_spirits.txt | generic_fortify_the_borders | Сохранено после просмотра |
| nw_spr_southern_example | Итальянский пример | common/ideas/nw_starting_spirits.txt | generic_communism_drift_bonus | Сохранено после просмотра |
| nw_pol_imperial_autonomy | Расширенные права автономии | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_fin_imperial_autonomy | Расширенные права автономии | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_ion_greek_proxy | Греческое прокси-государство | common/ideas/nw_starting_spirits.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw_man_commission_statute | Статут 1921 года | common/ideas/nw_starting_spirits.txt | generic_neutrality_drift_bonus | Переписано |
| nw25_fra_compromise | Национальный административный компромисс | common/ideas/nw_three_powers.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw25_fra_directives | Власть государственных директив | common/ideas/nw_three_powers.txt | generic_central_management | Сохранено после просмотра |
| nw25_fra_resilience | Диверсифицированный кредитный портфель | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_fra_eastern_market | Восточный кредитный рынок | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_fra_credit_shock | Замороженные русские обязательства | common/ideas/nw_three_powers.txt | generic_foreign_capital | Переписано |
| nw25_investment_cost | Расходы переходной программы | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_domestic_investment | Внутренние промышленные заказы | common/ideas/nw_three_powers.txt | generic_foreign_capital | Переписано |
| nw25_fra_credit_partner | Французская кредитная линия | common/ideas/nw_three_powers.txt | generic_foreign_capital | Переписано |
| nw25_fra_partner | Французское хозяйственное соглашение | common/ideas/nw_three_powers.txt | generic_production_bonus | Переписано |
| nw25_fra_network | Средиземноморская сеть гарантий | common/ideas/nw_three_powers.txt | generic_navy_bonus | Переписано |
| nw25_fra_network_full | Разветвлённая средиземноморская сеть | common/ideas/nw_three_powers.txt | generic_navy_bonus | Сохранено после просмотра |
| nw25_trade_orders | Договорные экспортные заказы | common/ideas/nw_three_powers.txt | generic_foreign_capital | Переписано |
| nw25_tariff_cost | Цена тарифного спора | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_alsace_transition | Переходное управление Эльзасом | common/ideas/nw_three_powers.txt | generic_constitutional_guarantees | Сохранено после просмотра |
| nw25_sri_federation | Федерация итальянских советов | common/ideas/nw_three_powers.txt | generic_local_self_management | Сохранено после просмотра |
| nw25_sri_central | Центральная комиссия снабжения | common/ideas/nw_three_powers.txt | generic_goods_red_bonus | Сохранено после просмотра |
| nw25_sri_cooperatives | Кооперативное хозяйство | common/ideas/nw_three_powers.txt | generic_agrarian_reform | Сохранено после просмотра |
| nw25_sri_industry | Производственные советы | common/ideas/nw_three_powers.txt | generic_production_bonus | Сохранено после просмотра |
| nw25_sri_retooling | Перестройка производственных цепочек | common/ideas/nw_three_powers.txt | generic_central_management | Переписано |
| nw25_sri_council_dispute | Спор местных советов | common/ideas/nw_three_powers.txt | generic_disjointed_gov | Переписано |
| nw25_sri_grain_shortage | Срыв сельских поставок | common/ideas/nw_three_powers.txt | generic_agrarian_society | Сохранено после просмотра |
| nw25_sri_militia | Территориальная оборона | common/ideas/nw_three_powers.txt | generic_war_preparation | Сохранено после просмотра |
| nw25_sri_regular | Единое республиканское командование | common/ideas/nw_three_powers.txt | generic_army_war_college | Переписано |
| nw25_sri_requisitions | Чрезвычайные поставки | common/ideas/nw_three_powers.txt | generic_agrarian_society | Переписано |
| nw25_sri_partner | Итальянское торговое соглашение | common/ideas/nw_three_powers.txt | generic_foreign_capital | Переписано |
| nw25_sri_reconstruction | Восстановление итальянского хозяйства | common/ideas/nw_three_powers.txt | generic_production_bonus | Переписано |
| nw25_eng_balanced | Сбалансированное казначейство | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_eng_recovery | Восстановление занятости | common/ideas/nw_three_powers.txt | generic_pp_unity_bonus | Переписано |
| nw25_eng_austerity | Социальная цена сокращений | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_eng_pressure | Чрезвычайные бюджетные ограничения | common/ideas/nw_three_powers.txt | generic_foreign_capital | Сохранено после просмотра |
| nw25_eng_fleet_crisis | Кризис морских расходов | common/ideas/nw_three_powers.txt | generic_navy_bonus | Переписано |
| nw25_eng_fleet_compact | Соглашение с флотом | common/ideas/nw_three_powers.txt | generic_navy_bonus | Сохранено после просмотра |
| nw25_eng_atlantic | Атлантический приоритет | common/ideas/nw_three_powers.txt | generic_sea_focused_navy | Переписано |
| nw25_eng_eastern | Восточная морская станция | common/ideas/nw_three_powers.txt | generic_navy_bonus | Переписано |
| nw25_eng_atlantic_modern | Модернизация океанского сопровождения | common/ideas/nw_three_powers.txt | generic_navy_bonus | Сохранено после просмотра |
| nw25_eng_eastern_modern | Модернизация дальнего снабжения | common/ideas/nw_three_powers.txt | generic_goods_red_bonus | Сохранено после просмотра |
| nw25_eng_partner | Британский договор снабжения | common/ideas/nw_three_powers.txt | generic_goods_red_bonus | Переписано |
| nw25_eng_commonwealth | Договорное содружество | common/ideas/nw_three_powers.txt | generic_constitutional_guarantees | Переписано |
| nw25_eng_commonwealth_full | Разветвлённое договорное содружество | common/ideas/nw_three_powers.txt | generic_constitutional_guarantees | Переписано |
| nw25_eng_commerce | Морская коммерческая сеть | common/ideas/nw_three_powers.txt | generic_navy_bonus | Переписано |
