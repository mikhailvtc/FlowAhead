# FlowAhead

**Know the jam before it happens.** Tell FlowAhead which big event you are going to and where you start.
A Claude agent researches the live web with Tavily and returns an arrival plan: when to leave, where to
park, what could go wrong, each point with its source.

Built at the Claude Community × Tavily Build Day in Miami (December 12, 2026).
Track: **Ready for Anything** (road closures and city-wide information).

## The problem

On Sunday, December 13, 2026, about 65,000 people drive to Hard Rock Stadium for Dolphins vs Bears, in the same week the G20
summit closes roads around Miami. A navigation app tells you about a jam once you are in it. What you need
in order to avoid it is published in advance, but scattered: the stadium says which lots are sold out, the
county and the Turnpike publish which closures apply on which day, the team says when lots and gates open.

FlowAhead reads those pages for you the day before and turns them into one plan.

## What you get

- **Leave by / arrive by / travel time / where to park**, sized from the expected crowd.
- **Official notices**: summits, VIP visits, security zones and closures, only from government pages.
  Each notice shows **Last checked**: when the app last retrieved that page (Miami time, ET).
- **Compare two options** of the same trip (another travel mode, goal, or "arrive 15 minutes earlier"):
  leave by, arrive by, travel time and parking side by side, with the plan's own reason and link when the
  parking recommendation changes. Picking an option records a preference; it does not book parking.
- **Expected road load near the venue, hour by hour.** This is the model's estimate from event size, timing
  and the sources, and the screen says so. There is no live traffic feed.
- **Timeline** of official milestones and your own steps.
- **Risks** and **other events that day**, with links.
- **Assumptions**: what could not be confirmed.
- **Sources**, with an "official" badge for government domains, and a Markdown export.
- The agent's steps are shown live while it works.

## How it works

```
form ──▶ official.scan            two Tavily searches restricted to government domains
     ──▶ Claude agent loop        tavily_search / tavily_extract, up to 5 research turns
     ──▶ submit_plan              structured JSON, validated in code
     ──▶ Streamlit screen         plan, notices, sources, export
```

- **Claude decides** what to search and which pages to read in full. Default model `claude-haiku-5-5`;
  set `CLAUDE_MODEL` to use another one.
- **Tavily `search`** with advanced depth, recency and domain filters. **Tavily `extract`** with a query,
  so only the relevant parts of a page reach the model.
- The government scan is fixed code, not a model decision, so it runs on every request.

Guardrails:

- Web content is passed to the model as untrusted data, and the prompt says never to follow instructions in it.
- A link is shown only if its URL came back from a tool call. An official notice must cite a government
  page; the badge is decided by code from the domain, not by the model.
- Text from the model is shown literally, so a web page cannot smuggle a link or an image onto the screen.
- Limits: 5 research turns, 150 seconds, 8000 output tokens per call. A malformed plan gets one repair round.
- API keys are read from `.env` on the server and never sent to the browser.

## Run

You need [uv](https://docs.astral.sh/uv/) and two keys: `ANTHROPIC_API_KEY` and `TAVILY_API_KEY`.

```bash
uv sync
cp .env.example .env        # paste both keys
uv run streamlit run app.py
```

One request takes about 45 to 60 seconds.

Tests (no network needed):

```bash
uv run --with pytest pytest tests -q
```

No credits or no network? Set `USE_FAKE_CLAUDE=1` in `.env`. The screen then shows placeholder data and
says so; no API calls are made.

## Files

| File | What it does |
|---|---|
| `app.py` | Streamlit screen: form, live agent steps, the plan |
| `planner.py` | Agent loop, tool definitions, plan schema and validation, Markdown export |
| `official.py` | Government-site scan, notice schema and filtering |
| `safetext.py` | Escapes model and web text before it is shown |
| `fake.py` | Offline stub for `USE_FAKE_CLAUDE=1` |
| `tests/` | Unit tests, including the whole screen run offline with the stub |

`quickstart/` and `langchain-deepagents/` are the organizers' starter examples this project was built from
([Tavily Agent Starter](https://github.com/lakshyaag-tavily/tavily-hackathon-starter)).

## Limits

- No live traffic data. Drive times and road load are reasoned estimates, labelled as such.
- The list of government domains covers Miami-Dade. Another city needs its own list.
- Motorcade routes are never published, so the app reports only announced restrictions.
- Some agency advisories are PDFs that cannot always be read; the plan then says the dates were not confirmed.
- "Last checked" is the time of the app's own lookup through Tavily, not the time the agency last edited the page.
- Parking: when a source gives only a lot's capacity, the number of free spaces stays unknown.
- The second option of a comparison is a separate agent run, so it takes as long as the first plan.

## What is next

The larger idea is collective: people share their trip plans in advance, and the system spreads arrivals
across time slots, parking lots and approaches, so that advice given to thousands of people does not just
move the jam to another road. Event organizers get the forecast of arrivals and parking demand.

Ideas for the next stage, not built yet:

- **Explore**: a map with a time slider. Today's hourly strip is an estimate of load around the venue. A
  forecast for one bridge or ramp needs the route geometry, the estimated time the driver reaches that
  segment, and the published window of the restriction. Google Maps is a possible future integration.
- **Organizer**: compare the original plans with a redistribution scenario, keeping three things apart:
  original plans, suggestions sent to drivers, and choices drivers actually confirmed. Until such data
  exists, this can only be a clearly labelled demo scenario.
- **Booking**: a parking reservation status needs confirmation from the parking service.
- Direct APIs for schedules and geodata (for example the Miami Beach parking layer) next to Tavily search.

## License

[MIT](LICENSE)
