# FlowAhead

### ▶ Live demo: <https://mikhailvtc.github.io/FlowAhead/>

**Know the jam before it happens.** Tell FlowAhead which big event you are going to and where you start.
A Claude agent researches the live web with Tavily and returns an arrival plan: when to leave, where to
park, what could go wrong, each point with its source.

Built at the Claude Community × Tavily Build Day in Miami (December 12, 2026).
Track: **Ready for Anything** (road closures and city-wide information).

## Demo and links

**Live demo: <https://mikhailvtc.github.io/FlowAhead/>** opens in the browser, no install and no keys.
It is the demo story: one scenario seen by a guest, an organizer and a city coordinator on the real map
of Wynwood. The crowd in it is simulated, and the page says so.

[![FlowAhead demo video: 55 seconds, with voice-over](docs/demo-poster.jpg)](https://mikhailvtc.github.io/FlowAhead/docs/FlowAhead-demo.mp4)

| What | Where |
|---|---|
| **Demo video**, 55 seconds with voice-over: how it works, step by step | [Play in the browser](https://mikhailvtc.github.io/FlowAhead/docs/FlowAhead-demo.mp4), file: [docs/FlowAhead-demo.mp4](docs/FlowAhead-demo.mp4) |
| **Slides**, the same five steps as a click-through page | [Open in the browser](https://mikhailvtc.github.io/FlowAhead/docs/FlowAhead-slideshow.html), file: [docs/FlowAhead-slideshow.html](docs/FlowAhead-slideshow.html) |
| **Demo story**: guest, organizer and city on one map, no server needed | [Open in the browser](https://mikhailvtc.github.io/FlowAhead/story.html), file: [story.html](story.html) |
| **2-minute pitch** | [PITCH.md](PITCH.md) |
| **Source code** | <https://github.com/mikhailvtc/FlowAhead> |
| **Starter this was built from** | [Tavily Agent Starter](https://github.com/lakshyaag-tavily/tavily-hackathon-starter) |
| **Built with** | [Claude API](https://docs.claude.com/) (agent loop with tools) and [Tavily](https://docs.tavily.com/) (search and extract) |

The video and the slides were recorded on the offline stub (`USE_FAKE_CLAUDE=1`), so the plan in them is
placeholder data and is labelled "Demo data". They show the earlier screen with Russian labels; the
interface is English-only now. To see real answers with sources, run the app (see [Run](#run)).

### The screens as they are now

[![Demo story: the guest's step](docs/story.jpg)](https://mikhailvtc.github.io/FlowAhead/story.html)

| Desktop screen | Phone screen |
|---|---|
| <img src="docs/desktop.jpg" alt="Desktop screen: the trip form, the map of Wynwood and the recommended parking" width="640"> | <img src="docs/phone.jpg" alt="Phone screen: the map and the recommended parking" width="220"> |

## The problem

On Sunday, December 13, 2026, about 65,000 people drive to Hard Rock Stadium for Dolphins vs Bears, in the same week the G20
summit closes roads around Miami. A navigation app tells you about a jam once you are in it. What you need
in order to avoid it is published in advance, but scattered: the stadium says which lots are sold out, the
county and the Turnpike publish which closures apply on which day, the team says when lots and gates open.

FlowAhead reads those pages for you the day before and turns them into one plan.

## What you get

- **Leave by / arrive by / travel time / where to park**, sized from the expected crowd. The plan is built
  for a trip in your own car.
- **Official notices**: summits, VIP visits, security zones and closures, only from government pages.
  Each notice shows **Last checked**: when the app last retrieved that page (Miami time, ET).
- **Compare two options** of the same trip (another goal, or "arrive 15 minutes earlier"):
  leave by, arrive by, travel time and parking side by side, with the plan's own reason and link when the
  parking recommendation changes. Picking an option records a preference; it does not book parking.
- **Expected road load near the venue, hour by hour.** This is the model's estimate from event size, timing
  and the sources, and the screen says so. There is no live traffic feed.
- **Timeline** of official milestones and your own steps.
- **Risks** and **other events that day**, with links.
- **Assumptions**: what could not be confirmed.
- **Sources**, with an "official" badge for government domains, and a Markdown export.
- The agent's steps are shown live while it works.

## Demo story: guest, organizer, city

`uv run streamlit run story.py` (or just open `story.html` in a browser, no server needed) tells the whole
idea in one screen, on the real map of Wynwood:

1. **Guest** opens the link from the ticket, sees that a concert next door ends as they arrive, and compares
   two ways out of the peak: arrive earlier, or park elsewhere and walk a few minutes. The last step is
   "Go to payment at the operator", shown as a handoff and marked **Demo**: nothing is opened or charged.
2. **Organizer** sees how many drivers chose each parking and each 15-minute window, planned and booked
   separately. When too many plan one entrance, one button offers an alternative; as guests accept it, the
   expected peak at that entrance goes down on the screen.
3. **City coordinator** sees neighbouring events together and can mark a street to keep clear for emergency
   services; guests who planned to park there get a new recommendation before they leave home.

Real on this screen: coordinates, street lines and walking routes (OpenStreetMap), the posted 545 WYN rates.
Simulated, and labelled so: guests' plans, bookings, acceptances and the concert. The comfortable level per
entrance is an assumption.

## Live example: this Build Day, in Wynwood

The app opens on a ready-made example: the Build Day itself (The DOCK, 400 NW 26th St, Saturday
December 12, 2026, 12 PM to 6 PM). The stadium example is one click away.

- **Map** with real geometry from OpenStreetMap: the venue, two garages and two open lots as separate
  markers, and the streets named for street parking as colored lines.
- **Your stay**: arrival time, departure time and vehicle height. For every parking option the app shows
  the cost of the whole stay, the walk to the venue, whether the vehicle fits, and the declared demand.
- **Shared board**: pick a parking option, declare the trip, and the next drivers see it. Declared trips
  are summed into a demand forecast, and the app recommends alternatives when your choice is the most
  requested one or does not fit the vehicle.
- The same facts go to the agent, so "Plan my arrival" checks today's rates, restrictions and local news
  with Tavily and answers with sources.

What is real and what is not, as the screen itself says:

| | |
|---|---|
| Real | Coordinates and street lines (OpenStreetMap). Rates and rules read on the operators' pages and the Miami Parking Authority site; for Wynwood Garage, whose operator page could not be read, figures from the reseller ParkMobile and a 2019 press release. A source link is shown where one exists. |
| Unknown | Live occupancy. It was not found on any page we could read, so the app never shows a number of free spaces. A price that is not posted is also shown as Unknown. |
| Forecast | Declared demand: trips that users announced in advance. Intent, not measurement. |
| Simulated | The demo trips: generated in memory, never stored, labelled simulated, with a switch to turn them off. |
| Estimate | Cost (published rate, prorated), walking time (along the street grid, not a routed path), road load by hour (Claude). |

What could be confirmed on December 12, 2026, each fact read twice by independent agents through Tavily:

- 545 WYN Garage (Legacy Parking): the posted hourly table and the 12-hour weekend rate of $15. The page does
  not say which of the two is charged for a six-hour Saturday stay, so the screen shows both as a range.
- Miami Parking Authority pilot, since December 1, 2026: $5.00/h in high-demand zones (NW 24th St, NW 28th St,
  NW 3rd Ave, NW 2nd Ave) and $1.50/h in lower-demand zones, Fridays and Saturdays, 6 PM to midnight. The
  event ends at 6 PM; the standard daytime rate is not stated on the MPA pages we read, so street parking
  costs Unknown. NW 26th St is not named on the pilot page at all.
- Wynwood Garage: the operator's rate page could not be read, so its price is Unknown. Two reseller pages
  give different clearance heights (6'8" and 8'2"); the app shows both and answers Unknown in between.
- 245 NW 27th St: no operator or price was found, and OpenStreetMap has no mapped address there.
- 318 NW 23rd St is the address of Mana Wynwood Convention Center; that its on-site lot is the one meant is
  an assumption, and the screen says so.
- OpenStreetMap maps curb parking lanes on one section only (NW 24th St); it is outlined on the map.

Not connected in this build: Google Maps Places and Routes (no key), so there is no live traffic. The map
uses keyless sources instead: satellite imagery from Esri World Imagery, and walking routes from each garage
and lot to the venue, routed once on OpenStreetMap data (OSRM foot profile, routing.openstreetmap.de) and
saved in `wynwood_geo.json`. Links open the same walk in Google Maps or Apple Maps. Labels such as
"~240 cars" on a street are an estimate of room at the curb (drawn length, 6.7 m per car, both sides, 70%
usable), not a count of real or free spaces. Confirmations of arrival and of leaving a space are not built yet.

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
- Limits: 5 research turns, 150 seconds, 16000 output tokens per call. A malformed plan gets one repair round.
- API keys are read from `.env` on the server and never sent to the browser.

## Run

You need [uv](https://docs.astral.sh/uv/) and two keys: `ANTHROPIC_API_KEY` and `TAVILY_API_KEY`.

```bash
uv sync
cp .env.example .env        # paste both keys
uv run streamlit run mobile.py     # the phone screen: a map on top, the plan in a sheet over it
```

`mobile.py` is the main screen and is made for a phone. `uv run streamlit run app.py` opens the wide desktop
screen with the same data and agent, plus the side-by-side comparison of two options.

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
| `mobile.py` | Main screen, for a phone: map, recommended parking, live agent steps, the plan |
| `story.py`, `storypage.py`, `story_template.html` | Demo story screen: three roles on one map; `story.html` is the built standalone page |
| `index.html`, `.nojekyll`, `docs/` | GitHub Pages entry (redirects to the demo story), screenshots, demo video and slides |
| `app.py` | Desktop screen: form, shared board, live agent steps, the plan, comparison of two options |
| `planner.py` | Agent loop, tool definitions, plan schema and validation, Markdown export |
| `official.py` | Government-site scan, notice schema and filtering |
| `safetext.py` | Escapes model and web text before it is shown |
| `crowd.py` | Shared board: declared trips (SQLite), counts, the summary handed to the agent |
| `buildday.py` | The Build Day example: parking options, cost of a stay, height check, demand forecast, ranking |
| `wynwood_geo.json` | Venue, parking points and street lines from OpenStreetMap |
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
