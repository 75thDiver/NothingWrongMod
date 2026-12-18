# Рабочие фрагменты Paradox Script

[Маршруты](sources.csv) · [Механики](SYSTEMS.md) · [Обзор](README.md)

Примеры с префиксом `nw_lab_` написаны для разбора. Они находятся только в документации. Служебные ID, ключи локализации, категории и точки вызова потребуют регистрации при реализации. Примеры не составляют общий сценарий. Небольшие фрагменты из установленных файлов отмечены отдельно. Полный связанный код открывает `python -B DESIGN/REFERENCE_LAB/sources.py ИМЯ --show`.

## 1. Одна обязательная подготовка и один из двух партнёров

Внутри `focus`. Оба блока `prerequisite` нужны одновременно. Вторая строка задаёт два допустимых маршрута. Стрелка от карты фокусов и право кабинета заключить соглашение проверяются отдельно. Относительные координаты относятся к якорю, их надо пересчитать вместе с соседями.

```pdx
prerequisite = { focus = nw_lab_conference }
prerequisite = { focus = nw_lab_civilian_delegation focus = nw_lab_army_delegation }
relative_position_id = nw_lab_conference
x = 0
y = 2
available = { has_country_flag = nw_lab_mandate }
```

Контрольные случаи. Без конференции закрыто даже при двух делегациях. С конференцией и одной делегацией решает мандат. Потеря мандата требует отдельного решения автора о судьбе уже начатого фокуса. Прообраз альтернативы — `anschluss`. В [индексе деревьев](focus_delta.csv) сходные сочетания указаны в `mixed`.

## 2. Событие во время фокуса и предварительный показ

Фрагменты из `common/national_focus/Ukraine.txt` Kaiserredux, маршрут `congress`. Первый блок расположен прямо в фокусе. Второй внутри `completion_reward`.

```pdx
select_effect = {
    country_event = {
        id = ukrsoc.11
        days = 4
    }
}
```

```pdx
effect_tooltip = { country_event = ukrsoc.11 }
```

Вызов один. Упоминание события в подсказке не должно образовать второе ребро при подсчёте переходов. Уже поставленное в очередь событие следует проверять при отмене фокуса. Если продолжение зависит от результата, безопаснее назначать его из подтверждённого варианта события.

## 3. Миссия с тремя исходами

Схема `duma` и `liman`. Это три разных места. Первый эффект вызывается правительством при открытии сессии, второй завершает её. Заголовок категории регистрируется отдельно. В примере одну страну можно вызвать на слушание только однажды. Это исключает срабатывание старого ответа на новую петицию.

```pdx
nw_lab_open_hearing = {
    if = {
        limit = { NOT = { has_country_flag = nw_lab_hearing_started } }
        set_country_flag = nw_lab_hearing_started
        set_country_flag = nw_lab_hearing_open
        activate_mission = nw_lab_hearing
    }
}
nw_lab_close_hearing = {
    clr_country_flag = nw_lab_hearing_open
    clr_country_flag = nw_lab_report_ready
}
```

В `common/decisions/`. Открытая миссия оставляет время на подготовку. Отзыв полномочий внешним скриптом закрывает заседание без санкций. Оба нормальных исхода переходят к одному событию. Подготовка доклада задана внешним условием `nw_lab_report_ready`.

```pdx
nw_lab_chamber = {
    nw_lab_hearing = {
        allowed = { always = no }
        selectable_mission = yes
        days_mission_timeout = 75
        available = { has_country_flag = nw_lab_report_ready }
        cancel_trigger = { NOT = { has_country_flag = nw_lab_hearing_open } }
        complete_effect = {
            set_country_flag = nw_lab_submitted
            nw_lab_close_hearing = yes
            country_event = { id = nwlab.1 }
        }
        timeout_effect = {
            nw_lab_close_hearing = yes
            country_event = { id = nwlab.1 }
        }
        ai_will_do = { factor = 1 }
    }
}
```

В `events/`. Доступен ровно один ответ. Локализация должна объяснять, почему выводы различаются.

```pdx
add_namespace = nwlab
country_event = {
    id = nwlab.1
    title = nwlab.1.t
    desc = nwlab.1.d
    is_triggered_only = yes
    fire_only_once = yes
    option = {
        name = nwlab.1.a
        trigger = { has_country_flag = nw_lab_submitted }
        add_political_power = 15
    }
    option = {
        name = nwlab.1.b
        trigger = { NOT = { has_country_flag = nw_lab_submitted } }
        add_political_power = -15
    }
}
```

Обязательная проверка в игре — ручная активация миссии при `allowed = { always = no }` в нужной категории, как в KX. Затем досрочное завершение, отсутствие доклада на 75-й день, отзыв, сохранение за день до срока и ИИ. Заданные числа иллюстрируют разные последствия.

## 4. Голосование без ошибки на нечётном числе мест

Сценарный эффект страны после подсчёта голосов, по мотивам `bronzehill` и `ncr`. Большинство от всех действующих мандатов. При пустой палате предложение не принимается. Сравнение строгое. Альтернативная формула для большинства от присутствующих потребует другого знаменателя.

```pdx
nw_lab_count_majority = {
    clr_country_flag = nw_lab_passed
    set_temp_variable = { doubled = nw_lab_ayes }
    multiply_temp_variable = { doubled = 2 }
    if = {
        limit = {
            check_variable = { nw_lab_seats > 0 }
            check_variable = { doubled > nw_lab_seats }
        }
        set_country_flag = nw_lab_passed
    }
}
```

| Мест | За | Исход |
|---:|---:|---|
| 397 | 198 | Нет |
| 397 | 199 | Да |
| 400 | 200 | Нет |
| 400 | 201 | Да |
| 0 | 0 | Нет |

Проверка данных предшествует расчёту. Сумма голосов за, против и воздержавшихся должна совпадать с числом учитываемых мест. В действующей Германии `common/scripted_effects/nw_ger_bills.txt:500` порог 199 уже указан напрямую. Замена требуется лишь при другой модели числа мандатов.

## 5. Как одному закону дать один эффект

Практический пример из Nothing Wrong. `nwb_begin_reading` открывает чтение на 14 дней и отмечает важность. `nwb_finish_reading` пересчитывает голоса и по приоритету проверяет резервирование, недобор голосов и возражение по важному законопроекту. `nwb_close_reading` снимает временные флаги, сохраняя ID для последующих последствий. После принятия `nwb_update_laws` заново собирает значения из действующих актов.

Определение из `common/dynamic_modifiers/nw_ger_session.txt`.

```pdx
nwb_laws = {
    enable = { always = yes }
    icon = GFX_idea_generic_production_bonus
    consumer_goods_factor = nwb_law_goods
    stability_factor = nwb_law_stability
    industrial_capacity_factory = nwb_law_output
    production_speed_buildings_factor = nwb_law_speed
    industrial_capacity_dockyard = nwb_law_ships
    political_power_gain = nwb_law_power
}
```

Пример пересчёта для отдельного условного закона. Обнуление перед сборкой защищает от двойного начисления. Постоянные стройки и разовые выплаты должны идти при принятии, иначе каждый пересчёт будет повторять их.

```pdx
nw_lab_refresh_program = {
    set_variable = { nw_lab_cost = 0 }
    if = {
        limit = { has_country_flag = nw_lab_act }
        add_to_variable = { nw_lab_cost = 0.02 }
        if = {
            limit = { NOT = { has_dynamic_modifier = { modifier = nw_lab_program } } }
            add_dynamic_modifier = { modifier = nw_lab_program }
        }
    }
    else_if = {
        limit = { has_dynamic_modifier = { modifier = nw_lab_program } }
        remove_dynamic_modifier = { modifier = nw_lab_program }
    }
}
```

В `common/dynamic_modifiers/` для этого примера.

```pdx
nw_lab_program = {
    enable = { always = yes }
    consumer_goods_factor = nw_lab_cost
}
```

Проверить два последовательных пересчёта, отмену последнего акта и восстановление после загрузки. Множитель потребительских товаров требует сверки итогового значения в экономическом окне. Его нельзя без проверки описывать как две дополнительные фабрики или два процентных пункта от общей доли.

## 6. Переход между сторонами кризиса

По мотивам `july`. Эффект вызывается в области вступающей страны. Только один кризис использует эти массивы. Участники с неопределившейся позицией отсутствуют в обоих списках. Повторный вызов для того же участника не создаёт вторую запись.

```pdx
nw_lab_support_defence = {
    if = {
        limit = { is_in_array = { array = global.nw_lab_attack value = THIS } }
        remove_from_array = { array = global.nw_lab_attack value = THIS }
    }
    if = {
        limit = { NOT = { is_in_array = { array = global.nw_lab_defence value = THIS } } }
        add_to_array = { global.nw_lab_defence = THIS }
    }
}
nw_lab_end_dispute = {
    clear_array = global.nw_lab_attack
    clear_array = global.nw_lab_defence
}
```

В реальной системе должны быть и обратный переход, и правила вступления, и проверка существования адресата. Смена стороны не обязана автоматически менять уже начатые войны. Для трёх и более лагерей лучше один общий эффект выхода, как в TGWR.

## 7. Давление с задержкой и разным темпом восстановления

Вариант для одной страны на основе `buffer`. `nw_lab_raw` — уровень по текущим данным, `nw_lab_level` — уже действующая ступень. Внешний периодический вызов нужен только пока идёт кризис.

```pdx
nw_lab_review_pressure = {
    if = {
        limit = { check_variable = { nw_lab_raw > nw_lab_level } }
        set_variable = { nw_lab_down = 0 }
        add_to_variable = { nw_lab_up = 1 }
        if = {
            limit = { check_variable = { nw_lab_up > 2 } }
            set_variable = { nw_lab_level = nw_lab_raw }
            set_variable = { nw_lab_up = 0 }
        }
    }
    else_if = {
        limit = { check_variable = { nw_lab_raw < nw_lab_level } }
        set_variable = { nw_lab_up = 0 }
        add_to_variable = { nw_lab_down = 1 }
        if = {
            limit = { check_variable = { nw_lab_down > 2 } }
            subtract_from_variable = { nw_lab_level = 1 }
            set_variable = { nw_lab_down = 0 }
        }
    }
    else = {
        set_variable = { nw_lab_up = 0 }
        set_variable = { nw_lab_down = 0 }
    }
    clamp_variable = { var = nw_lab_level min = 0 max = 4 }
}
```

Инициализация задаёт все счётчики и уровень нулём. При входе 3, 3, 0 ступень остаётся нулевой. При 3, 3, 3 поднимается до трёх. Следующие 0, 0, 0 опускают её до двух. Длительность зависит от частоты проверки. Ежедневный вызов вместо ежемесячного изменит смысл механики.

## 8. Когда пересчитывать интерфейс

Фрагмент категории выборов из `common/scripted_guis/r56_GER_election_gui.txt`, маршрут `chart`. Внутренний блок окна содержит привязку к версии данных.

```pdx
window_name = "r56_GER_election_gui"
context_type = decision_category
dirty = pie_chart_dirty
```

Со стороны логики обновление нужно после изменения списка, а также после смены закона, выбранной партии или отображаемых последствий, если окно от них зависит. Если счётчик живёт у страны, изменения глобальной повестки тоже должны дойти до её окна. В MD несколько окон читают общую `global.EU_dirty_update_var`.

Проверка проходит в три этапа. Сначала сопоставляются имена окон, привязки и источники значений. Затем проверяются размеры, перекрытия и подсказки на предпросмотре. Наконец в HOI4 меняются данные при уже открытом окне и после повторного входа. Первые два этапа не доказывают, что сработала перерисовка.
