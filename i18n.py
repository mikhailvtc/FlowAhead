"""Interface language for the screen: English by default, Russian with ?lang=ru or the switch at the top.

Keys are the English strings themselves, so the English UI needs no table and a missing translation
falls back to English instead of breaking the screen.
"""

from __future__ import annotations

import streamlit as st

LANGS = {"en": "English", "ru": "Русский"}

RU = {
    "Satellite view": "Вид со спутника",
    "Walking route to the venue": "Пеший маршрут до площадки",
    "walking route": "пеший маршрут",
    "{} → {}: {} m on foot (OpenStreetMap routing)": "{} → {}: {} м пешком (маршрут по данным OpenStreetMap)",
    "Open in Google Maps": "Открыть в Google Maps",
    "Open in Apple Maps": "Открыть в Apple Maps",
    "Parking type": "Тип парковки",
    "parallel, both sides (OpenStreetMap, one section)": "параллельная, по обеим сторонам (OpenStreetMap, один участок)",
    "not mapped in OpenStreetMap, check the signs": "в OpenStreetMap не указан, смотрите знаки",
    "Room at the curb (estimate): about {} cars along {} m, if parallel parking on both sides":
        "Места у бордюра (оценка): около {} машин на {} м, если парковка параллельная по обеим сторонам",
    "Labels like \"~240 cars\" are an estimate of room at the curb (length of the drawn section, "
    "6.7 m per car, both sides, 70% usable), not a count of real or free spaces.":
        "Подписи вида «~240 cars» — оценка места у бордюра (длина нарисованного участка, 6,7 м на машину, "
        "обе стороны, 70% бордюра), а не число реальных или свободных мест.",
    # agent steps
    "Search:": "Поиск:",
    "Reading the page to confirm:": "Читаю страницу, чтобы проверить:",
    # congestion levels
    "free": "свободно",
    "light": "легко",
    "busy": "плотно",
    "heavy": "тяжело",
    "jam": "пробка",
    "n/a": "н/д",
    # plan
    "Demo stub is on (USE_FAKE_CLAUDE=1): placeholder data, no live calls were made.":
        "Включена заглушка (USE_FAKE_CLAUDE=1): данные условные, реальных запросов не было.",
    "Your event": "Ваше событие",
    "starts {}": "начало {}",
    "Expected crowd:": "Ожидается людей:",
    "Attendance source": "Источник по числу зрителей",
    "Official notices": "Официальные уведомления",
    "Government pages only. Motorcade routes are never published: only announced restrictions are shown.":
        "Только государственные сайты. Маршруты кортежей не публикуются: показаны лишь объявленные ограничения.",
    "Leave by": "Выехать до",
    "Arrive by": "Прибыть до",
    "Travel time (estimate)": "Время в пути (оценка)",
    "Parking details": "Подробно о парковке",
    "Route advice": "Советы по маршруту",
    "Expected road load near the venue": "Ожидаемая загрузка дорог у площадки",
    "Claude's estimate from event size, timing and the sources below. "
    "It is not measured traffic. Hover a block to see the reasoning.":
        "Оценка Claude по размеру события, времени и источникам ниже. "
        "Это не измеренный трафик. Наведите на блок, чтобы увидеть объяснение.",
    "Why these levels": "Почему такие уровни",
    "Your timeline": "Ваш план по времени",
    "🚗 your steps · 🏟️ official schedule": "🚗 ваши шаги · 🏟️ официальное расписание",
    "What could go wrong": "Что может пойти не так",
    "No specific risks found.": "Конкретных рисков не найдено.",
    "source": "источник",
    "Also happening that day": "Что ещё проходит в этот день",
    ", about {:,} people": ", около {:,} чел.",
    "Assumptions and what could not be confirmed": "Допущения и что не удалось подтвердить",
    "Sources": "Источники",
    "No sources.": "Источников нет.",
    " 🏛️ official": " 🏛️ официальный",
    "Download plan (Markdown)": "Скачать план (Markdown)",
    "{} · {} web lookups · {:.0f}s": "{} · запросов в веб: {} · {:.0f} с",
    # header and form
    "Know the jam before it happens. Tell us where you are going: Claude researches the live web with Tavily "
    "(official schedules, parking, closures, other events that day) and builds your arrival plan with sources.":
        "Узнайте о пробке до того, как в неё попадёте. Скажите, куда едете: Claude через Tavily изучает свежие "
        "данные в вебе (официальное расписание, парковки, перекрытия, другие события в этот день) и составляет "
        "план приезда со ссылками на источники.",
    "Missing in .env: {}. For an offline demo set USE_FAKE_CLAUDE=1.":
        "В .env не заполнено: {}. Для демо без сети задайте USE_FAKE_CLAUDE=1.",
    "Event": "Событие",
    "Starting from (a neighborhood is enough)": "Откуда едете (достаточно района)",
    "What matters most?": "Что важнее всего?",
    "Plan my arrival": "Спланировать приезд",
    "Be in my seat by the start with the least stress": "Сесть на место к началу без лишнего стресса",
    "Arrive early to tailgate": "Приехать заранее на тейлгейт",
    "Leave home as late as safely possible": "Выехать как можно позже, но без риска опоздать",
    "Claude is researching live sources…": "Claude изучает свежие источники…",
    "Could not build the plan": "Не удалось составить план",
    "How the agent got here ({} steps)": "Как агент пришёл к плану (шагов: {})",
    # last checked and the comparison of two options
    "Last checked: when FlowAhead last retrieved the page through Tavily.":
        "Last checked: когда FlowAhead в последний раз получил страницу через Tavily.",
    "Option A": "Вариант A",
    "Option B": "Вариант B",
    "Compare two options": "Сравнение двух вариантов",
    "Compare with a second option for the same trip": "Сравнить со вторым вариантом той же поездки",
    "Same event and starting point. Change what matters most, or describe another change.":
        "То же событие и та же точка старта. Измените приоритет или опишите другое изменение.",
    "Anything else to change? (optional)": "Что ещё изменить? (необязательно)",
    "Arrive 15 minutes earlier  ·  Another lot, a longer walk is fine":
        "Приехать на 15 минут раньше  ·  Другая парковка, можно пройтись подольше",
    "Build Option B": "Построить вариант B",
    "Change at least one thing to get a second option.": "Измените хотя бы что-то одно, чтобы получить второй вариант.",
    "Claude is researching Option B…": "Claude изучает вариант B…",
    "🔁 differs between the options. Times are estimates, as in the plan below.":
        "🔁 отличается между вариантами. Время — оценка, как и в плане ниже.",
    "Why the parking recommendation changes": "Почему меняется рекомендация по парковке",
    "Which option do you prefer?": "Какой вариант вам больше подходит?",
    "Choosing an option records your preference only. It does not reserve parking: "
    "a booking status needs confirmation from the parking service.":
        "Выбор варианта — это только ваше предпочтение. Место на парковке он не бронирует: "
        "статус брони должен подтвердить парковочный сервис.",
    "Full plan:": "Полный план:",
    # shared board of declared trips
    "Shared board: declared trips": "Общее табло: заявленные поездки",
    "Include simulated demo trips": "Показывать демо-заявки (simulated, смоделированы)",
    "Nobody has declared a trip to this event yet. Be the first: choose an approach and parking above.":
        "На это событие ещё никто не заявил поездку. Будьте первым: выберите подъезд и парковку выше.",
    "{} cars. Declared by users: {}, simulated demo: {}. Drivers who did not declare are not counted, "
    "so real roads carry more. Hover a cell for the number.":
        "Машин: {}. Заявили пользователи: {}, демо (simulated): {}. Кто не заявился, не учтён, "
        "поэтому на реальных дорогах машин больше.",
    "Approaches: cars arriving per 15 minutes": "Подъезды: сколько машин приезжает за 15 минут",
    "Parking: cars declared": "Парковки: сколько машин заявлено",
    "Lot capacity is not published, so the board shows declared cars, not free spaces.":
        "Вместимость лотов не публикуется, поэтому табло показывает заявленные машины, а не свободные места.",
    "Your route and parking": "Ваш маршрут и парковка",
    "declare them, and other drivers see the load in advance":
        "заявите их, и другие водители заранее увидят загрузку",
    "Parking or drop-off": "Парковка или высадка",
    "At the lot by": "На парковке к",
    "Add my trip to the shared board (anonymous: approach, parking, time)":
        "Добавить мою поездку на общее табло (анонимно: подъезд, парковка, время)",
    "Only declare my trip": "Только заявить поездку",
    "Trip not added to the board: choose an approach and a parking option first.":
        "Поездка не добавлена на табло: сначала выберите подъезд и парковку.",
    "Your trip is on the shared board. Thank you: the next drivers will see it.":
        "Ваша поездка на общем табло. Спасибо: следующие водители её увидят.",
    "Not decided yet: advise me": "Ещё не решил: посоветуйте",
    "Florida's Turnpike → NW 199th St": "Florida's Turnpike → NW 199th St",
    "I-95 → NW 199th St (from the east)": "I-95 → NW 199th St (с востока)",
    "NW 27th Ave (from the south)": "NW 27th Ave (с юга)",
    "I-75 / Palmetto (from the west)": "I-75 / Palmetto (с запада)",
    "Orange lots 1, 2, 3, 5A, 6 (inner, prepaid)": "Orange, лоты 1, 2, 3, 5A, 6 (внутренние, предоплата)",
    "Black North / South / East (inner, prepaid)": "Black North / South / East (внутренние, предоплата)",
    "Yellow lots 13/14–18 (prepaid)": "Yellow, лоты 13/14–18 (предоплата)",
    "Gray lots 30–33 (prepaid)": "Gray, лоты 30–33 (предоплата)",
    "Park & Ride Lot 70 + shuttle (Seminole Hard Rock)": "Park & Ride, лот 70 + шаттл (Seminole Hard Rock)",
    "Park & Ride Lot 95 + shuttle (Golden Glades)": "Park & Ride, лот 95 + шаттл (Golden Glades)",
    "Rideshare drop-off, Lot 44 (NW 199th St)": "Высадка из такси, лот 44 (NW 199th St)",
    # ready-made examples and the Build Day parking example
    "Ready-made examples": "Готовые примеры",
    "Build Day at The DOCK, Wynwood (today)": "Build Day в The DOCK, Wynwood (сегодня)",
    "Dolphins vs Bears, Hard Rock Stadium (Dec 13)": "Dolphins — Bears, Hard Rock Stadium (13 декабря)",
    "Live example: this Build Day, with the real parking around the venue":
        "Живой пример: этот Build Day и реальные парковки вокруг площадки",
    "Saturday, December 12, 2026, 12:00 PM to 6:00 PM": "суббота, 12 декабря 2026, 12:00–18:00",
    "event page": "страница события",
    "I arrive at the parking at": "Приезжаю на парковку в",
    "I leave at": "Уезжаю в",
    "Vehicle height, ft": "Высота автомобиля, футы",
    "Your stay": "Ваше время",
    "The departure time must be later than the arrival time.": "Время отъезда должно быть позже времени приезда.",
    "Choose an approach and a parking option from the list.": "Выберите подъезд и парковку из списка.",
    "fits": "проходит",
    "does not fit": "не проходит",
    "Unknown": "Unknown (нет данных)",
    "open air": "открытая",
    "clearance": "проезд по высоте",
    "Parking": "Парковка",
    "Cost for your stay": "Стоимость за всё время",
    "Walk to the venue": "Пешком до площадки",
    "about {} min ({} m)": "около {} мин ({} м)",
    "about {} min walk": "пешком около {} мин",
    "walk: Unknown": "пешком: Unknown (нет данных)",
    "Vehicle height": "Высота автомобиля",
    "Declared demand (forecast)": "Заявленный спрос (прогноз)",
    "{} of {} declared are simulated": "из {1} заявок simulated (смоделированы): {0}",
    "Occupancy now": "Занятость сейчас",
    "flat rate": "фиксированный тариф",
    "daily maximum": "дневной максимум",
    "rate not confirmed": "тариф не подтверждён",
    "leave after you arrive": "отъезд должен быть позже приезда",
    "the event": "событие",
    "garage": "гараж",
    "open lot": "открытая парковка",
    "street parking": "уличная парковка",
    "street parking, high-demand zone after 6 PM": "уличная парковка, зона высокого спроса после 18:00",
    "curb parking lanes mapped in OpenStreetMap": "парковочные полосы у бордюра, отмеченные в OpenStreetMap",
    "Parallel parking on both sides of this section, as mapped in OpenStreetMap":
        "Параллельная парковка по обеим сторонам этого участка, по данным OpenStreetMap",
    "Position: interpolated along the street, OpenStreetMap has no mapped address here":
        "Точка на карте: номер дома интерполирован вдоль улицы, точного адреса в OpenStreetMap нет",
    "Real geometry: © OpenStreetMap contributors. Lines mark the streets named for street parking. "
    "OpenStreetMap maps curb parking lanes only on this section: {}. For the other sections it does "
    "not say where parking is allowed, so check the signs. Hover for details.":
        "Реальная геометрия: © участники OpenStreetMap. Линии показывают улицы, названные для уличной парковки. "
        "Парковочные полосы у бордюра отмечены в OpenStreetMap только на этом участке: {}. Про остальные участки "
        "там не сказано, где парковка разрешена, поэтому смотрите знаки. Наведите курсор, чтобы увидеть детали.",
    "street parking, low-demand zone": "уличная парковка, зона низкого спроса",
    "Real geometry: © OpenStreetMap contributors. Lines mark the streets named for street parking; "
    "OpenStreetMap does not say which curb sections allow it, so check the signs. Hover for details.":
        "Реальная геометрия: © участники OpenStreetMap. Линии показывают улицы, названные для уличной парковки; "
        "в OpenStreetMap нет данных, на каких участках она разрешена, поэтому смотрите знаки. "
        "Наведите курсор, чтобы увидеть детали.",
    "Map data (wynwood_geo.json) is missing, so only the table is shown.":
        "Нет файла с данными карты (wynwood_geo.json), поэтому показана только таблица.",
    "Recommended for your stay": "Рекомендация на ваше время",
    "No option fits this vehicle height.": "Ни один вариант не подходит по высоте автомобиля.",
    "Your choice does not fit a {:g} ft vehicle.": "Ваш выбор не подходит для автомобиля высотой {:g} футов.",
    "Your choice is the most requested one at {}: {} declared cars.":
        "Ваш выбор самый востребованный в {}: заявлено машин: {}.",
    "Alternatives": "Альтернативы",
    "posted hourly table": "по опубликованной почасовой таблице",
    "${:g}/h after 6 PM": "${:g}/ч после 18:00",
    "${:g}/h": "${:g}/ч",
    "${:g}/h, ${:g}/h after 6 PM": "${:g}/ч, после 18:00 ${:g}/ч",
    "The peak is {:.0f}% of {} spaces ({})": "Пик — {:.0f}% от {} мест ({})",
    "not on the operator's page": "на странице оператора не указана",
    "6'8\" or 8'2\": two ParkMobile pages disagree": "6'8\" или 8'2\": две страницы ParkMobile расходятся",
    "What is real on this screen and what is not": "Что на этом экране реальное, а что нет",
    "**Forecast:** declared demand, the sum of trips that app users announced in advance.":
        "**Прогноз:** заявленный спрос, то есть сумма поездок, о которых пользователи сообщили заранее.",
    "**Simulated:** the demo trips. They are generated in memory, never stored, and can be switched off "
    "on the shared board below.":
        "**Simulated (смоделировано):** демо-заявки. Они создаются в памяти, не сохраняются, и их можно "
        "отключить на общем табло ниже.",
    "**Estimate:** road load by hour comes from Claude in the plan below; there is no live traffic feed. "
    "Google Maps Places and Routes are not connected in this build, so walking times are grid estimates.":
        "**Оценка:** загрузку дорог по часам даёт Claude в плане ниже; живых данных о трафике нет. "
        "Google Maps Places и Routes в этой сборке не подключены, поэтому время пешком — оценка по сетке улиц.",
    "**Live:** press Plan my arrival and Claude researches today's rates, restrictions and local news "
    "with Tavily, with sources.":
        "**Вживую:** нажмите «Спланировать приезд», и Claude через Tavily проверит сегодняшние тарифы, "
        "ограничения и местные новости, со ссылками на источники.",
    # Build Day example: operator texts and wording fixed after the review
    "The operator's rate table could not be read. ParkMobile, a reseller, showed $18.00 for a 3-hour reservation with no date: a quote, not a tariff. Open 24 hours.":
        'Прейскурант оператора прочитать не удалось. ParkMobile (посредник) показывал $18.00 за бронь на 3 часа без даты: это котировка, а не тариф. Работает круглосуточно.',
    'Posted rates: $3 for each hour up to $18 for 5 to 6 hours, $30 for 10 to 24 hours; 12 hours on a weekend (Friday 5 PM to Sunday midnight) $15. The table has no row for 6 to 7 hours, so the next row ($21) is used. Open 24 hours.':
        'Опубликованные тарифы: $3 за каждый час до $18 за 5–6 часов, $30 за 10–24 часа; 12 часов в выходные (с пятницы 17:00 до полуночи воскресенья) — $15. Строки для 6–7 часов в таблице нет, поэтому берётся следующая ($21). Работает круглосуточно.',
    'No operator or price was found for this address. Check on site that the lot is open.':
        'По этому адресу не найдено ни оператора, ни цены. Проверьте на месте, работает ли парковка.',
    'Assumption: this is the on-site lot of Mana Wynwood Convention Center, whose address this is (its guide gives no address for the lot). The guide, dated December 2024, describes a private 240-vehicle lot: $10 to $40 depending on the day, paid on entry, no in-and-out. The price for this date is not published.':
        'Предположение: это парковка Mana Wynwood Convention Center, чей это адрес (в гиде адрес парковки не указан). Гид от декабря 2024 года описывает частную парковку на 240 машин: от $10 до $40 в зависимости от дня, оплата при въезде, повторный въезд не предусмотрен. Цена на эту дату не опубликована.',
    'Not named on the pilot page. Whether paid street parking is allowed here and at what rate was not confirmed: see the signs.':
        'На странице пилота не названа. Разрешена ли здесь платная уличная парковка и по какому тарифу, подтвердить не удалось: смотрите знаки.',
    'Pilot high-demand zone 45357: $5.00/h on Fridays and Saturdays, 6 PM to midnight. Before 6 PM the standard rate applies; its amount is not stated on the pages we read.':
        'Зона высокого спроса пилота 45357: $5.00/ч по пятницам и субботам с 18:00 до полуночи. До 18:00 действует стандартный тариф; на прочитанных страницах его размер не указан.',
    'Pilot high-demand zone 45371: $5.00/h on Fridays and Saturdays, 6 PM to midnight. Before 6 PM the standard rate applies; its amount is not stated on the pages we read.':
        'Зона высокого спроса пилота 45371: $5.00/ч по пятницам и субботам с 18:00 до полуночи. До 18:00 действует стандартный тариф; на прочитанных страницах его размер не указан.',
    'Pilot high-demand zone 45352: $5.00/h on Fridays and Saturdays, 6 PM to midnight. Before 6 PM the standard rate applies; its amount is not stated on the pages we read.':
        'Зона высокого спроса пилота 45352: $5.00/ч по пятницам и субботам с 18:00 до полуночи. До 18:00 действует стандартный тариф; на прочитанных страницах его размер не указан.',
    'Pilot high-demand zone 45351: $5.00/h on Fridays and Saturdays, 6 PM to midnight. Before 6 PM the standard rate applies; its amount is not stated on the pages we read.':
        'Зона высокого спроса пилота 45351: $5.00/ч по пятницам и субботам с 18:00 до полуночи. До 18:00 действует стандартный тариф; на прочитанных страницах его размер не указан.',
    'Miami Parking Authority pilot in Wynwood since December 1, 2026: $5.00/h in high-demand zones and $1.50/h in lower-demand zones, Fridays and Saturdays from 6 PM to midnight. This event ends at 6 PM, so the pilot rate matters only if you stay later. Before 6 PM the standard rate applies; its amount is not stated on the Miami Parking Authority pages we read.':
        'Пилот Miami Parking Authority в Wynwood с 1 декабря 2026: $5.00/ч в зонах высокого спроса и $1.50/ч в зонах низкого спроса, по пятницам и субботам с 18:00 до полуночи. Событие заканчивается в 18:00, поэтому тариф пилота важен, только если вы остаётесь дольше. До 18:00 действует стандартный тариф; на прочитанных страницах Miami Parking Authority его размер не указан.',
    'declared cars at {1}: {0}; peak {2} at {3}':
        'заявлено машин в {1}: {0}; пик {2} в {3}',
    'declared cars at {1}: {0}':
        'заявлено машин в {1}: {0}',
    'no declared trips yet':
        'заявок пока нет',
    'open air; no posted clearance was found, check the sign':
        'под открытым небом; ограничение высоты не найдено, смотрите знак',
    'Clearance height is not confirmed: check the sign before you enter.':
        'Высота проезда не подтверждена: проверьте знак перед въездом.',
    'clearance not confirmed':
        'высота проезда не подтверждена',
    'Another option ranks higher for this stay: a posted price, a shorter walk or fewer declared cars.':
        'На это время другой вариант выше в списке: есть опубликованная цена, ближе идти или меньше заявок.',
    'Best first: options with a posted price, then the rest. Within each group the order is the cost of the stay + $0.50 per minute of walking + up to $5 for the most requested option at your arrival time; an option that does not fit the vehicle goes last. Cost comes from the published rate, the operator may round up. Walking is an estimate along the street grid, not a routed path.':
        'Сначала варианты с опубликованной ценой, затем остальные. Внутри группы порядок такой: стоимость за всё время + $0.50 за минуту ходьбы + до $5 для самого востребованного варианта на время вашего приезда; вариант, не подходящий по высоте, идёт последним. Стоимость берётся из опубликованного тарифа, оператор может округлять вверх. Пешая дистанция — оценка по сетке улиц, а не построенный маршрут.',
    "**Real:** coordinates and street geometry from OpenStreetMap; rates and rules read on the operators' pages and the Miami Parking Authority site; for Wynwood Garage, whose operator page could not be read, figures from the reseller ParkMobile and a 2019 press release. A source link is shown where one exists.":
        '**Реальное:** координаты и геометрия улиц из OpenStreetMap; тарифы и правила со страниц операторов и сайта Miami Parking Authority; для Wynwood Garage, страницу оператора которого прочитать не удалось, — данные посредника ParkMobile и пресс-релиза 2019 года. Ссылка на источник показана там, где он есть.',
    '**Unknown:** live occupancy. It was not found on any page we could read, so the app never shows a number of free spaces. A price that is not posted is Unknown too.':
        '**Unknown:** текущая занятость. Её не нашлось ни на одной прочитанной странице, поэтому приложение не показывает число свободных мест. Неопубликованная цена тоже Unknown.',
    'Forecast from declared trips: {} by users, {} simulated. It is intent, not a count of free spaces. Live occupancy was not found for these places, so it is shown as Unknown.':
        'Прогноз по заявленным поездкам: от пользователей {}, simulated (смоделировано) {}. Это намерения, а не число свободных мест. Текущая занятость по этим парковкам не найдена, поэтому статус Unknown.',
    'posted 12-hour weekend rate ${:g} or the posted hourly table ${:g}: the page does not say which applies':
        'опубликованный тариф выходного дня за 12 часов ${:g} или опубликованная почасовая таблица ${:g}: какой из двух применяется, на странице не сказано',
    'standard rate before 6 PM was not found on the pages read; ${:g}/h after 6 PM':
        'стандартный тариф до 18:00 на прочитанных страницах не найден; после 18:00 ${:g}/ч',
    '2019 press release':
        'пресс-релиз 2019 года',
    'Approach to the venue':
        'Подъезд к площадке',
    'Be there by the start with the least stress':
        'Быть на месте к началу без лишнего стресса',
    'Arrive early':
        'Приехать заранее',
    'This trip is already on the shared board.':
        'Эта поездка уже есть на общем табло.',
    "From the north (NW 29th St)": "С севера (NW 29th St)",
    "From the south (NW 20th St)": "С юга (NW 20th St)",
    "From the east (N Miami Ave)": "С востока (N Miami Ave)",
    "From the west (NW 5th Ave)": "С запада (NW 5th Ave)",
    "Wynwood Garage (321 NW 26th St)": "Гараж Wynwood Garage (321 NW 26th St)",
    "545 WYN Garage (545 NW 26th St)": "Гараж 545 WYN (545 NW 26th St)",
    "Parking lot (245 NW 27th St)": "Открытая парковка (245 NW 27th St)",
    "Parking lot (318 NW 23rd St)": "Открытая парковка (318 NW 23rd St)",
    "Street parking: NW 26th St": "Уличная парковка: NW 26th St",
    "Street parking: NW 24th St": "Уличная парковка: NW 24th St",
    "Street parking: NW 28th St": "Уличная парковка: NW 28th St",
    "Street parking: NW 3rd Ave": "Уличная парковка: NW 3rd Ave",
    "Street parking: NW 2nd Ave": "Уличная парковка: NW 2nd Ave",
    # the map-style screen: address fields, cards, tabs
    "An arrival plan for a big event: Claude checks schedules, parking and closures with Tavily.":
        "План приезда на большое событие: Claude проверяет расписание, парковки и перекрытия через Tavily.",
    "Another address": "Другой адрес",
    "Type an event or an address, or pick a venue below.": "Введите событие или адрес или выберите площадку ниже.",
    "Type the event or the address first.": "Сначала введите событие или адрес.",
    "Arrive": "Приезд",
    "Height, ft": "Высота, футы",
    "Leave": "Отъезд",
    "Trip settings: goal, approach, parking": "Параметры поездки: цель, подъезд, парковка",
    "Declare your approach and parking, and other drivers see the load in advance.":
        "Заявите подъезд и парковку — другие водители заранее увидят нагрузку.",
    "Parking options": "Варианты парковки",
    "Shared board": "Общее табло",
    "About the data": "О данных",
    "recommended": "рекомендуем",
    "Full table: published rates, clearance, sources": "Полная таблица: опубликованные тарифы, высота, источники",
    "Numbers like \"~240 cars\" are an estimate of room at the curb, not free spaces. "
    "© OpenStreetMap contributors.":
        "Числа вида «~240 cars» — оценка места у бордюра, а не свободные места. © Участники OpenStreetMap.",
    "From the north": "С севера",
    "From the south": "С юга",
    "From the east": "С востока",
    "From the west": "С запада",
    "Venue parking": "Парковка площадки",
    "Garage nearby": "Гараж рядом",
    "Street parking": "Уличная парковка",
    "Drop-off / rideshare": "Высадка / такси",
}


def lang() -> str:
    return st.session_state.get("lang", "en")


def t(text: str) -> str:
    """The English text, or its translation when the Russian interface is on."""
    return RU.get(text, text) if lang() == "ru" else text


def language_note() -> str:
    """Appended to the request so Claude writes the plan's text in the interface language."""
    return " (Write every text field of the plan in Russian.)" if lang() == "ru" else ""


def language_switch() -> None:
    """A small switch at the top of the page; the choice is kept in the URL (?lang=ru)."""
    wanted = st.query_params.get("lang", "en")
    choice = st.radio(
        "Language / Язык",
        list(LANGS),
        index=list(LANGS).index(wanted) if wanted in LANGS else 0,
        format_func=LANGS.get,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state["lang"] = choice
    if choice == "en":
        st.query_params.pop("lang", None)
    else:
        st.query_params["lang"] = choice
