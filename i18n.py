"""Interface language for the screen: English by default, Russian with ?lang=ru or the switch at the top.

Keys are the English strings themselves, so the English UI needs no table and a missing translation
falls back to English instead of breaking the screen.
"""

from __future__ import annotations

import streamlit as st

LANGS = {"en": "English", "ru": "Русский"}

RU = {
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
    "Park / drop-off": "Парковка / высадка",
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
    "How are you getting there?": "Как добираетесь?",
    "People in your group": "Сколько вас человек",
    "What matters most?": "Что важнее всего?",
    "Plan my arrival": "Спланировать приезд",
    "Car (I need parking)": "На машине (нужна парковка)",
    "Rideshare (Uber / Lyft)": "Такси (Uber / Lyft)",
    "Public transit or shuttle": "Общественный транспорт или шаттл",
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
    "Same event, starting point and group. Change how you travel, what matters most, or both.":
        "То же событие, та же точка старта и группа. Измените способ поездки, приоритет или и то и другое.",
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
