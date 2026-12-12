# FlowAhead — 2-minute pitch

## English

**Problem (20 s).** Tomorrow about 65,000 people drive to Hard Rock Stadium, in the same week the G20
summit closes roads around Miami. A navigation app tells you about the jam once you are in it. Everything
you need to avoid it is published in advance, but it is scattered: the stadium, the county, the Turnpike
and the team each publish their own page.

**What it does (30 s).** Tell FlowAhead which event you are going to and where you start. A Claude agent
researches the live web with Tavily and returns one arrival plan: when to leave, where to park, what could
go wrong. Every point has its source.

**Demo (50 s).**
1. The phone screen opens on a real example: this Build Day in Wynwood, on a real map.
2. Run a request. The agent's steps are shown live: what it searches and which pages it reads.
3. The plan: leave by, arrive by, where to park, risks, other events that day.
4. Official notices come only from government pages, each with "Last checked".
5. Compare two options side by side: arrive earlier, or park elsewhere and walk.

**Why you can trust it (20 s).** A link is shown only if it came back from a Tavily call. The "official"
badge is decided by code from the domain, not by the model. The road-load chart is the model's estimate,
and the screen says so. Web pages are treated as data, never as instructions.

**Built with** Claude (agent loop with tools) and Tavily (search and extract).

## Русский

**Проблема (20 с).** Завтра около 65 000 человек едут на Hard Rock Stadium, и в ту же неделю саммит G20
перекрывает дороги вокруг Майами. Навигатор сообщает о пробке, когда вы уже в ней. Всё, что нужно, чтобы
её избежать, опубликовано заранее, но разбросано: стадион, округ, платная трасса и команда публикуют
каждый свою страницу.

**Что делает (30 с).** Скажите FlowAhead, на какое событие вы едете и откуда. Агент на Claude изучает
веб через Tavily и возвращает один план: когда выехать, где парковаться, что может пойти не так.
У каждого пункта есть источник.

**Демо (50 с).**
1. Телефонный экран открывается на живом примере: этот Build Day в Wynwood, на настоящей карте.
2. Запускаем запрос. Шаги агента видны вживую: что он ищет и какие страницы читает.
3. План: выехать до, приехать к, где парковаться, риски, другие события дня.
4. Официальные уведомления — только с государственных страниц, у каждого «Last checked».
5. Сравнение двух вариантов рядом: приехать раньше или припарковаться дальше и пройти пешком.

**Почему этому можно верить (20 с).** Ссылка показывается, только если она пришла из вызова Tavily.
Значок «official» ставит код по домену, а не модель. График загрузки дорог — оценка модели, и на экране
это написано. Веб-страницы — данные, а не инструкции.

**Сделано на** Claude (агентный цикл с инструментами) и Tavily (поиск и извлечение).
