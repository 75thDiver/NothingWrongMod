# События шести кампаний

[К обзору кампаний](../../CONCEPT_TREES_1936.md)

[Перечень фокусов](focus-index.md)

Тексты и ответы из русской локализации. При выборе правительства, заключении договора или смене состава делегации игра может скрыть часть вариантов. Технический блок показывает действия и веса вариантов для ИИ.

## Франция

### Мэры у закрытых дверей · nw_congress.1

В списке гостей Государственного совета не оказалось мэра одного из крупнейших лионских предместий. Привратник узнал его по фотографии в газете и всё же впустил. За ним в зал вошли ещё семнадцать выборных от рабочих кварталов.

Министр внутренних дел предлагает отложить заседание. Сам Моррас уже попросил поставить вдоль стены дополнительные стулья.

- Пусть каждый назовёт свой округ.
- Сегодня слово получат префекты.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.1.a
  ai_chance = { factor = 55 }
  add_stability = 0.025 add_political_power = -15
 }
option = {
  name = nw_congress.1.b
  ai_chance = { factor = 45 }
  add_political_power = 50 add_stability = -0.015
 }
~~~

</details>


### Два билета до Страсбурга · nw_congress.2

К прошению из Нанси приложены два старых билета. До новых ограничений их владелица каждое воскресенье ездила к дочери в Страсбург. Теперь на ту же поездку нужно разрешение префекта.

Пограничная служба настаивает, что воскресными поездами пользуются немецкие осведомители. Мэр предлагает отвечать за пассажиров поимённо.

- Примем поручительство мэрии.
- Усилим наряды на вокзалах.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.2.a
  ai_chance = { factor = 52 }
  add_stability = 0.035 add_war_support = -0.01
 }
option = {
  name = nw_congress.2.b
  ai_chance = { factor = 48 }
  add_war_support = 0.04 add_political_power = -15
 }
~~~

</details>


### Кому достанутся ключи от тоннеля · nw_congress.3

В проекте соглашения о военной помощи появилась новая строка. Французский командир получит право открыть тоннель Мон-Сени при обрыве связи с Турином.

Юристы на набережной Орсе просят вычеркнуть её до отправки. Итальянцы слишком хорошо помнят, как временные гарнизоны превращаются в постоянные.

- Пусть ключи останутся у итальянцев.
- Запросим доступ на случай войны.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.3.a
  ai_chance = { factor = 60 }
  add_political_power = 25 if = { limit = { country_exists = SPM } SPM = { add_stability = 0.02 } }
 }
option = {
  name = nw_congress.3.b
  ai_chance = { factor = 40 }
  army_experience = 15 if = { limit = { country_exists = SPM NOT = { has_war_with = SPM } } SPM = { country_event = { id = nw_congress.4 } } }
 }
~~~

</details>


### Вторая связка ключей · nw_congress.4

Французская миссия просит предоставить ей ключи от западного тоннеля на случай обрыва телефонной линии. На заседании комиссии инженер железной дороги заметил, что перерезать провод сможет любой человек с кусачками.

- Оставим ключи у дежурного по станции.
- Предоставим доступ в обмен на оборудование.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.4.a
  ai_chance = { factor = 65 }
  add_political_power = 35 FRA = { add_political_power = -10 }
 }
option = {
  name = nw_congress.4.b
  ai_chance = { factor = 35 }
  nw_econ_build_arms_factory_1 = yes add_stability = -0.025 FRA = { add_political_power = -25 }
 }
~~~

</details>


### Ворота Бийанкура · nw_congress.5

К ночи бастующие пустили на завод смену кочегаров. Условились, что люди в котельной проследят за давлением и не дадут пустить машины.

Полицейский комиссар ждёт у телефона. У него в руках ордер на арест двух зачинщиков, а один из них сейчас дежурит у котла.

- Пусть смена закончит работу.
- Задержать обоих у проходной.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.5.a
  ai_chance = { factor = 60 }
  add_political_power = -25 add_stability = 0.025
 }
option = {
  name = nw_congress.5.b
  ai_chance = { factor = 40 }
  add_stability = -0.02 add_command_power = 20
 }
~~~

</details>


### Места в первом классе · nw_congress.6

На причале Марселя остались шесть семей, у которых на руках действительные билеты. Места заняли чиновники с семьями. Газетчик из «Пти Марсейе» просит назвать фамилии пассажиров.

- Чиновники дождутся обратного рейса.
- Пусть казначейство вернёт деньги.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.6.a
  ai_chance = { factor = 55 }
  add_stability = 0.025 add_political_power = -15
 }
option = {
  name = nw_congress.6.b
  ai_chance = { factor = 45 }
  add_political_power = 25 add_stability = -0.01
 }
~~~

</details>


## Британия

### Письмо из Оттавы · nw_congress.10

В доминионах читают те же американские газеты, что и при дворе. Канадский премьер просит сообщить заранее, кто будет говорить от имени короны при следующем династическом споре.

Секретарь кабинета нашёл в архиве два прецедента. В одном случае Лондон советовался с премьерами, в другом поставил их перед свершившимся фактом.

- Пошлём копии всем кабинетам.
- Ответим в частном порядке.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.10.a
  ai_chance = { factor = 65 }
  add_stability = 0.02 add_political_power = -10
 }
option = {
  name = nw_congress.10.b
  ai_chance = { factor = 35 }
  add_political_power = 35
 }
~~~

</details>


### Стоимость одной мили · nw_congress.11

На карте путь вокруг мыса Доброй Надежды выглядит расточительством. Казначей нарисовал рядом ещё одну карту, на которой обозначил места закупки дешёвого топлива. Разница в цене оказалась невелика.

Остаётся разница во времени. Командующий в Сингапуре не хочет ждать лишние недели.

- Платить за срочные рейсы через канал.
- Выделить угольщики для длинного перехода.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.11.a
  ai_chance = { factor = 60 }
  add_political_power = -25 navy_experience = 30 if = { limit = { country_exists = EGY } EGY = { add_political_power = 15 } }
 }
option = {
  name = nw_congress.11.b
  ai_chance = { factor = 40 }
  add_equipment_to_stockpile = { type = convoy_1 amount = 15 producer = ROOT } add_political_power = -20
 }
~~~

</details>


### Образец из Бомбея · nw_congress.12

На стол английского представителя легли два куска одинаковой ткани. Индийский стоит на треть дешевле. Хозяин фабрики поинтересовался, нет ли у гостя каталога с ценами на станки.

К вечеру делегация раскололась. Владельцам прядилен пора ехать домой, машиностроители просят ещё неделю.

- Оплатить вторую неделю.
- Пусть переговоры ведёт консул.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.12.a
  ai_chance = { factor = 60 }
  add_political_power = -25 add_tech_bonus = { name = NW_ENG_looms bonus = 0.5 uses = 1 category = industry }
 }
option = {
  name = nw_congress.12.b
  ai_chance = { factor = 40 }
  add_political_power = 25
 }
~~~

</details>


### Сигнал с флагмана · nw_congress.13

Механики ручаются, что корабль дойдёт до порта своим ходом. Капитан настаивает, что посреди океана терять ему уже нечего. Если лопнет ещё одна трубка, в котельной погибнет вся вахта.

- Передать ход буксиру.
- Оставить решение капитану.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.13.a
  ai_chance = { factor = 70 }
  add_political_power = -20 subtract_from_variable = { var = nw_eng_sailor_grievances value = 8 } nw_eng_refresh = yes
 }
option = {
  name = nw_congress.13.b
  ai_chance = { factor = 30 }
  navy_experience = 20 add_to_variable = { var = nw_eng_sailor_grievances value = 5 } nw_eng_refresh = yes
 }
~~~

</details>


## Неаполь

### Две стопки мандатов · nw_congress.20

Секретарь съезда отложил в сторону мандаты делегатов, избранных во вторую смену. Если считать только утренние собрания, у редакции «Аванти!» достаточно голосов, чтобы закрыть прения.

Из Палермо привезли протоколы с подписями ночных грузчиков. Грамши попросил прочесть их вслух. Муссолини потребовал показать ведомости и с материка.

- Пересчитать голоса при делегатах.
- Передать спор мандатной комиссии.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.20.a
  ai_chance = { factor = 60 }
  add_stability = 0.03 add_political_power = -15
 }
option = {
  name = nw_congress.20.b
  ai_chance = { factor = 40 }
  add_political_power = 35 add_stability = -0.01
 }
~~~

</details>


### Мука в долг · nw_congress.21

На пристани Палермо стоит гружёный пароход. Кооператив отказывается отпускать зерно по старой цене, пока в Неаполе не расплатятся за прошлую поставку. У городских пекарен осталось муки до пятницы.

- Выдать аванс из кассы совета.
- Расплатиться инструментом.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.21.a
  ai_chance = { factor = 60 }
  add_political_power = -35 add_stability = 0.045
 }
option = {
  name = nw_congress.21.b
  ai_chance = { factor = 40 }
  add_political_power = 25 add_stability = -0.01 nw_econ_other_roads = yes
 }
~~~

</details>


### Чей уголь в котельной · nw_congress.22

На острове задержали паром. Таможня хочет получить пошлину за уголь, которым он заправлялся в Неаполе. В ответ капитан предъявил квитанцию за обратный рейс. За тот же уголь с него уже взяли деньги в Мессине.

Делегаты от порта требуют вернуть пошлину ещё до открытия заседания.

- Касса вернёт деньги.
- Разберём заявление в общем порядке.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.22.a
  ai_chance = { factor = 60 }
  add_political_power = -25 add_to_variable = { var = nw_sri_council_cohesion value = 10 } nw_sri_refresh = yes
 }
option = {
  name = nw_congress.22.b
  ai_chance = { factor = 40 }
  add_political_power = 25 subtract_from_variable = { var = nw_sri_council_cohesion value = 5 } nw_sri_refresh = yes
 }
~~~

</details>


### Последний конверт · nw_congress.23

При разборе старого лазарета нашли пачку писем на имя одного капрала из Умбрии. Его мать по сей день посылает деньги на лечение. В книге пациентов последняя запись о нём датирована июнем 1927 года.

- Поручить розыск приходским священникам.
- Передать дело союзу ветеранов.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.23.a
  ai_chance = { factor = 50 }
  add_stability = 0.02
 }
option = {
  name = nw_congress.23.b
  ai_chance = { factor = 50 }
  add_war_support = 0.025
 }
~~~

</details>


## Турин

### Запечатанный пакет · nw_congress.30

В письме из Парижа есть приложение с перечнем станций и мостов. У нескольких названий французский офицер карандашом указал численность караула. Премьер успел прочесть лишь первую страницу, когда в кабинет вошли депутаты от оппозиции.

Председатель палаты готов созвать закрытую комиссию. Редактор туринской газеты уже знает, что именно искать в протоколе.

- Передать оригинал комиссии.
- Опубликовать перечень станций.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.30.a
  ai_chance = { factor = 70 }
  add_political_power = 35
 }
option = {
  name = nw_congress.30.b
  ai_chance = { factor = 30 }
  add_stability = 0.025 add_war_support = 0.015
 }
~~~

</details>


### Условия кредита · nw_congress.31

Париж согласен оплатить новые прессы для арсенала. В тексте договора есть и право осмотра заводов без предупреждения. Директор арсенала спрашивает, распространяется ли это право на цех, где испытывают затворы.

- Принять инспекторов на год.
- Запросить кредит без инспекции.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.31.a
  ai_chance = { factor = 45 }
  add_timed_idea = { idea = nw_story_inspection days = 365 } nw_econ_build_arms_factory_1 = yes
 }
option = {
  name = nw_congress.31.b
  ai_chance = { factor = 55 }
  if = { limit = { country_exists = FRA NOT = { has_war_with = FRA } } FRA = { country_event = { id = nw_congress.35 } } } else = { add_political_power = 25 }
 }
~~~

</details>


### Снять телефон на заставе? · nw_congress.32

Начальник пограничной охраны просит уточнить приказ. Французская линия всё ещё соединяет два штаба. Если её отключить сейчас, восстановление связи в случае нападения займёт несколько суток.

- Оставить прямую линию.
- Отозвать запрос о французской защите.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.32.a
  ai_chance = { factor = 70 }
  add_stability = 0.02 army_experience = 10
 }
option = {
  name = nw_congress.32.b
  ai_chance = { factor = 30 }
  remove_ideas = nw_spm_french_shelter if = { limit = { is_guaranteed_by = FRA } FRA = { diplomatic_relation = { country = SPM relation = guarantee active = no } } } add_political_power = 70 add_war_support = 0.03
 }
~~~

</details>


### Гость из Савойского дома · nw_congress.33

На пригласительном билете напечатали старый титул принца. Республиканцы грозят покинуть трибуну, если оркестр сыграет королевский марш. Из дома Савойи передали, что принц готов прийти в штатском.

- Усадить его в ложе почётных гостей.
- Ограничиться приглашением ветеранов.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.33.a
  ai_chance = { factor = 65 }
  add_popularity = { ideology = neutrality popularity = 0.03 } add_war_support = 0.025
 }
option = {
  name = nw_congress.33.b
  ai_chance = { factor = 35 }
  add_popularity = { ideology = democratic popularity = 0.03 } add_stability = 0.015
 }
~~~

</details>


### Подпись на обороте · nw_congress.34

Итальянские семьи едут из Болоньи в Рим с паспортами государства, которого больше нет. На обратной стороне каждого документа таможенники оставляют пометки. На некоторых паспортах уже не осталось чистого места.

- Признавать старые паспорта ещё пять лет.
- Печатать новые документы в Турине.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.34.a
  ai_chance = { factor = 70 }
  add_stability = 0.035
 }
option = {
  name = nw_congress.34.b
  ai_chance = { factor = 30 }
  add_political_power = 45
 }
~~~

</details>


### Пьемонт торгуется · nw_congress.35

Турин просит предоставить станки в кредит без права посещать его арсеналы. Посол считает, что жёсткий ответ толкнёт итальянцев к переговорам с Веной.

- Пусть за оборудование отвечает банк.
- Откажем в кредите.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.35.a
  ai_chance = { factor = 65 }
  add_political_power = -25 if = { limit = { country_exists = SPM } SPM = { nw_econ_build_industrial_complex_1 = yes } }
 }
option = {
  name = nw_congress.35.b
  ai_chance = { factor = 35 }
  add_political_power = 20 if = { limit = { country_exists = SPM } SPM = { add_war_support = 0.025 } }
 }
~~~

</details>


### Два залога на один пресс · nw_congress.36

Пристав принёс в мастерскую предписание опечатать пресс. На станине уже висит другая печать с гербом туринского суда. Мастер просит хотя бы закончить последнюю партию деталей, иначе встанет сборка грузовиков.

- Выдать поручительство казны.
- Передать спор в суд.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.36.a
  ai_chance = { factor = 55 }
  add_political_power = -25 add_equipment_to_stockpile = { type = motorized_equipment_1 amount = 100 producer = ROOT }
 }
option = {
  name = nw_congress.36.b
  ai_chance = { factor = 45 }
  add_political_power = 20
 }
~~~

</details>


### Опоздавшая делегация · nw_congress.37

Секретарь палаты принял телеграмму за пять минут до окончания прений. Сардинцы просили перенести голосование до утра. Вчера министрам хватало двух голосов, чтобы провести смету без островной фракции.

- Палата соберётся завтра.
- Депутатам был известен срок.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.37.a
  ai_chance = { factor = 70 }
  add_political_power = -20 add_stability = 0.025
 }
option = {
  name = nw_congress.37.b
  ai_chance = { factor = 30 }
  add_political_power = 30 add_stability = -0.015
 }
~~~

</details>


## США

### Третий список выборщиков · nw_congress.40

Три штаба ведут подсчёт до рассвета. На Среднем Западе фермеры поддержали Лэндона, в больших городах ждут победы Рузвельта. Южные штаты один за другим отдают голоса Хьюи Лонгу.

В редакциях задержали утренний выпуск. Из последних округов приходят уточнённые данные.

- Рузвельт удерживает Белый дом.
- Большинство у Лэндона.
- Лонг побеждает с перевесом в несколько голосов.


<details><summary>Условия и эффекты в коде</summary>

~~~text
trigger = { tag = USA has_government = democratic date > 1936.10.31 date < 1937.1.1 NOT = { has_country_flag = nw_story_counted } }
option = {
  name = nw_congress.40.a
  ai_chance = { factor = 45 }
  set_country_flag = nw_story_counted hidden_effect = { nw_bulletin_usa = yes } set_country_flag = nw_story_fdr add_political_power = 55
 }
option = {
  name = nw_congress.40.b
  ai_chance = { factor = 24 }
  set_country_flag = nw_story_counted hidden_effect = { nw_bulletin_usa = yes } set_country_flag = nw_story_landon set_party_name = { ideology = democratic name = USA_republican_party long_name = USA_republican_party } create_country_leader = { name = "Alf Landon" picture = "gfx/leaders/NW/nw_landon.dds" expire = "1965.1.1" ideology = conservatism traits = { staunch_constitutionalist } } nw_sync_subideology_effects = yes
 }
option = {
  name = nw_congress.40.c
  ai_chance = { factor = 31 }
  set_country_flag = nw_story_counted hidden_effect = { nw_bulletin_usa = yes } set_country_flag = nw_story_long set_party_name = { ideology = democratic name = nw_long_short long_name = nw_long_full } add_country_leader_role = { character = nw_people_long promote_leader = yes country_leader = { ideology = populism expire = "2000.1.1" } } nw_sync_subideology_effects = yes
 }
~~~

</details>


### Поправка перед полуночью · nw_congress.41

Председатель комитета по ассигнованиям получил недостающие голоса. В обмен верфи Юга должны получить первый заказ на ремонт кораблей. Из галереи уже несут записку о том, что рабочие северных штатов узнали об уговоре.

- Согласиться на ремонтный контракт.
- Распределить заказы на открытом конкурсе.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.41.a
  ai_chance = { factor = 50 }
  add_political_power = -40 if = { limit = { any_owned_state = { is_coastal = yes is_controlled_by = ROOT impassable = no } } random_owned_controlled_state = { limit = { is_coastal = yes impassable = no } add_extra_state_shared_building_slots = 1 add_building_construction = { type = dockyard level = 1 instant_build = yes } } } else = { navy_experience = 20 }
 }
option = {
  name = nw_congress.41.b
  ai_chance = { factor = 50 }
  add_stability = 0.035 navy_experience = 10
 }
~~~

</details>


### Пристани Манилы · nw_congress.42

Делегация Филиппин готова обсуждать обслуживание американских кораблей после ухода администрации. Срок аренды причалов стал последним спорным пунктом. Город хочет получить часть портовых сборов уже в этом году.

- Направим сборы в городскую кассу.
- Оплатим портовые работы из морского бюджета.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.42.a
  ai_chance = { factor = 65 }
  add_political_power = -20 if = { limit = { country_exists = PHI } PHI = { nw_econ_build_industrial_complex_1 = yes add_stability = 0.03 } }
 }
option = {
  name = nw_congress.42.b
  ai_chance = { factor = 35 }
  navy_experience = 20 add_political_power = -15
 }
~~~

</details>


### Восемь миль до моста · nw_congress.43

Подрядчик получил чек за восемь миль нового шоссе. На карте дорога кончается у воды. Соседний округ вычеркнул мост из сметы после первых же слушаний.

Из Белого дома прислали записку. Президент просит предъявить ему договор с обеими подписями.

- Проверить книги обоих округов.
- Вызвать губернатора в Вашингтон.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.43.a
  ai_chance = { factor = 60 }
  add_political_power = -20 add_stability = 0.025
 }
option = {
  name = nw_congress.43.b
  ai_chance = { factor = 40 }
  add_political_power = 25
 }
~~~

</details>


### Порт назначения · nw_congress.44

Судовладелец под присягой подтвердил, что в Гаване ящики примет торговый дом. В какой порт они отправятся дальше, он сказать отказался. Таможенный инспектор считает, что за ночь на борту успели сменить флаг.

- Вывести судно на внешний рейд.
- Взыскать залог с торгового дома.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.44.a
  ai_chance = { factor = 55 }
  navy_experience = 15
 }
option = {
  name = nw_congress.44.b
  ai_chance = { factor = 45 }
  add_political_power = 25
 }
~~~

</details>


## Вена и земли империи

### Счёт за венгерские эшелоны · nw_congress.50

На месте главы венгерской делегации лежит накладная от декабря 1921 года. В графе получателя стоит печать полкового штаба. В графе оплаты за четырнадцать лет так и не появилось ни одной отметки.

Франц Фердинанд помнит эшелоны, которыми тогда перебрасывали войска. Признание долга откроет дорогу тысячам исков. Отказ грозит срывом сессии ещё до чтения сметы.

- Признать долг железных дорог.
- Потребовать подлинники всех квитанций.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.50.a
  ai_chance = { factor = 55 }
  add_ideas = nw_story_arrears add_political_power = -30 add_to_variable = { var = nw_federal_trust value = 6 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.50.b
  ai_chance = { factor = 45 }
  add_ideas = nw_story_arrears add_political_power = 25 add_to_variable = { var = nw_federal_trust value = -5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
~~~

</details>


### Голос из Праги · nw_congress.51

Представитель пражских машиностроителей положил на стол сломанную буксу. Контракт достался цеху с худшим образцом, потому что закупочная комиссия приняла только заявки на немецком языке.

Секретарь готов принять перевод. Промышленники требуют рассматривать чешский подлинник наравне с немецким.

- Открыть чешскую приёмную.
- Расходы на перевод возьмёт Вена.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.51.a
  ai_chance = { factor = 60 }
  add_political_power = -20 set_country_flag = nw_prague_heard add_to_variable = { var = nw_federal_trust value = 5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.51.b
  ai_chance = { factor = 40 }
  add_stability = 0.02 add_political_power = -10
 }
~~~

</details>


### Квитанции из жестяной коробки · nw_congress.52

Вдова начальника станции сохранила копии накладных в коробке из-под кофе. Суммы сходятся с книгами Будапешта. Теперь в канцелярии спорят, кто возместит проценты за просрочку.

- Казна оплатит и проценты.
- Вернём только стоимость перевозки.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.52.a
  ai_chance = { factor = 55 }
  add_political_power = -40 set_country_flag = nw_bills_paid add_to_variable = { var = nw_federal_trust value = 7 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.52.b
  ai_chance = { factor = 45 }
  add_political_power = -10 add_stability = 0.015
 }
~~~

</details>


### Спор о венгерских станциях · nw_congress.53

Министр прибыл в Будапешт без полномочий подписать договор. В его расписании остались пустыми две графы. Кто отдаст приказ на погрузку гонведа и чья казна заплатит за вагоны?

- Оставим отправку за венгерским штабом.
- Вена должна оплатить всё вперёд.


<details><summary>Условия и эффекты в коде</summary>

~~~text
trigger = { is_subject_of = AUS }
option = {
  name = nw_congress.53.a
  ai_chance = { factor = 60 modifier = { factor = 2 AUS = { has_country_flag = nw_bills_paid } } }
  army_experience = 20 AUS = { set_country_flag = nw_answer_HUN set_country_flag = nw_assent_HUN add_to_variable = { var = nw_federal_trust value = 5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
option = {
  name = nw_congress.53.b
  ai_chance = { factor = 40 }
  add_political_power = 40 AUS = { set_country_flag = nw_answer_HUN add_to_variable = { var = nw_federal_trust value = -4 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
~~~

</details>


### Окно для порта · nw_congress.54

Дирекция порта показала делегатам график приливов. Если воинский поезд займёт путь у причала на два часа дольше, пароход уйдёт только завтра. Австрийский представитель предложил держать запасной путь свободным.

- Примем предложение диспетчеров.
- За каждый сорванный рейс потребуем компенсацию.


<details><summary>Условия и эффекты в коде</summary>

~~~text
trigger = { is_subject_of = AUS }
option = {
  name = nw_congress.54.a
  ai_chance = { factor = 60 modifier = { factor = 2 AUS = { has_country_flag = nw_prague_heard } } }
  navy_experience = 25 AUS = { set_country_flag = nw_answer_CRO set_country_flag = nw_assent_CRO add_to_variable = { var = nw_federal_trust value = 5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
option = {
  name = nw_congress.54.b
  ai_chance = { factor = 40 }
  add_political_power = 40 AUS = { set_country_flag = nw_answer_CRO add_to_variable = { var = nw_federal_trust value = -4 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
~~~

</details>


### Вагоны для жатвы · nw_congress.55

В прошлом августе зерно простояло у станции до дождей. Земельный сейм требует выделить товарные вагоны до начала манёвров. Военное ведомство предлагает прислать взамен армейские грузовики.

- Согласимся на подвоз к элеваторам.
- Пусть военные перенесут учения.


<details><summary>Условия и эффекты в коде</summary>

~~~text
trigger = { is_subject_of = AUS }
option = {
  name = nw_congress.55.a
  ai_chance = { factor = 60 modifier = { factor = 2 AUS = { has_country_flag = nw_bills_paid } } }
  add_equipment_to_stockpile = { type = motorized_equipment_1 amount = 220 producer = ROOT } AUS = { set_country_flag = nw_answer_GAL set_country_flag = nw_assent_GAL add_to_variable = { var = nw_federal_trust value = 5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
option = {
  name = nw_congress.55.b
  ai_chance = { factor = 40 }
  add_political_power = 40 AUS = { set_country_flag = nw_answer_GAL add_to_variable = { var = nw_federal_trust value = -4 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
~~~

</details>


### Оговорки к протоколу · nw_congress.56

Против отдельных пунктов расписания секретарь поставил звёздочки. Уполномоченные требуют напечатать свои замечания в первом же выпуске правительственного вестника.

Редактор оставил под них целую полосу. Двор решит, кому она достанется.

- Напечатать все замечания.
- Опубликовать только тарифы.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.56.a
  ai_chance = { factor = 60 }
  add_stability = 0.02 add_political_power = -25 add_to_variable = { var = nw_federal_trust value = 4 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.56.b
  ai_chance = { factor = 40 }
  add_political_power = 30 add_to_variable = { var = nw_federal_trust value = -4 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
~~~

</details>


### Иск на семнадцать крон · nw_congress.57

Владелец маленькой пражской мастерской пришёл без адвоката. Его убыток меньше стоимости поездки в Вену. Дело слушают при полном зале, поскольку по тому же тарифу в пути задержались ещё триста вагонов.

- Оплатить иск и дорогу истца.
- Взыскать расходы с виновной дороги.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.57.a
  ai_chance = { factor = 65 }
  add_political_power = -20 add_to_variable = { var = nw_federal_trust value = 6 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.57.b
  ai_chance = { factor = 35 }
  add_political_power = 20 add_to_variable = { var = nw_federal_trust value = -2 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
~~~

</details>


### Депутация у ворот · nw_congress.58

Когда караул сменился во второй раз, председатели всё ещё ждали под дождём у Хофбурга. Адъютант предложил провести их к наследнику. Один из делегатов спросил, кто подпишет обещания молодого эрцгерцога.

- Отто встретится с ними при свидетелях.
- Закрыть ворота до утра.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.58.a
  ai_chance = { factor = 55 }
  add_political_power = -25 add_to_variable = { var = nw_federal_trust value = 7 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.58.b
  ai_chance = { factor = 45 }
  add_war_support = 0.025 add_to_variable = { var = nw_federal_trust value = -5 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
~~~

</details>


### Отто встаёт со своего места · nw_congress.59

Наследник дочитал проект, закрыл папку и предложил присутствующим назвать одну уступку, которую ещё можно сделать сегодня. Из галереи донёсся смех. Первым поднял руку министр финансов.

На столе остался резерв на выкуп спорных накладных. Если отдать его землям, императору придётся отложить закупку вагонов.

- Выкупить накладные.
- Направить деньги в вагонные депо.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.59.a
  ai_chance = { factor = 55 }
  add_political_power = -45 add_to_variable = { var = nw_federal_trust value = 8 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 }
 }
option = {
  name = nw_congress.59.b
  ai_chance = { factor = 45 }
  add_equipment_to_stockpile = { type = train_equipment_1 amount = 12 producer = ROOT }
 }
~~~

</details>


### Красная черта в наказе · nw_congress.60

Секретарь сейма провёл красную черту под расходами на школы и больницы. Из Вены просят разрешения взять из этих денег аванс на общие перевозки. До отхода поезда остаётся час.

- Отложим выплату до голосования.
- Дадим аванс под расписку.


<details><summary>Условия и эффекты в коде</summary>

~~~text
option = {
  name = nw_congress.60.a
  ai_chance = { factor = 55 }
  add_political_power = 30 AUS = { add_to_variable = { var = nw_federal_trust value = -2 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
option = {
  name = nw_congress.60.b
  ai_chance = { factor = 45 }
  add_stability = 0.02 AUS = { add_to_variable = { var = nw_federal_trust value = 3 } clamp_variable = { var = nw_federal_trust min = 0 max = 100 } }
 }
~~~

</details>
