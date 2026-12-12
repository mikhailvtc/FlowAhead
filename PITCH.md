# FlowAhead — 2-minute pitch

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
