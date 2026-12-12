"""Tests for official.py. No network: Tavily is replaced by a stub."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import official  # noqa: E402

GOV = "https://www.miamidade.gov/global/release.page?id=1"
FED = "https://www.federalregister.gov/documents/2026/12/14/x/security-zone"
NEWS = "https://www.nbcmiami.com/g20"
WEAK = "https://www.fdot.gov/weak"


class StubTavily:
    """Returns `results` for every search, or only for the search over `only_for` domains."""

    def __init__(self, results=None, fail=False, only_for=None, pages=None, fail_extract=False):
        self.results, self.fail, self.only_for, self.calls = results or [], fail, only_for, []
        self.pages, self.fail_extract, self.extracted = pages or {}, fail_extract, []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("boom")
        if self.only_for and kwargs["include_domains"] != self.only_for:
            return {"results": []}
        return {"results": self.results}

    def extract(self, **kwargs):
        self.extracted.append(kwargs["urls"])
        if self.fail_extract:
            raise RuntimeError("boom")
        return {"results": [{"url": u, "raw_content": self.pages[u]} for u in kwargs["urls"] if u in self.pages]}


def collect():
    steps = []
    return steps, lambda kind, text: steps.append((kind, text))


def test_is_official():
    assert official.is_official(GOV)
    assert official.is_official("https://public-inspection.federalregister.gov/2026-1.pdf")
    assert official.is_official("https://www.cityofdoral.com/News-articles/G20")
    assert official.is_official("https://tfr.faa.gov/tfr3?page=detail_6_2194")
    assert not official.is_official(NEWS)
    assert not official.is_official("https://miamidade.gov.evil.com/g20")
    assert not official.is_official("https://notmiamigov.com/")
    assert not official.is_official("ftp://miamidade.gov/file")
    assert not official.is_official(None)


def test_is_official_rejects_urls_a_browser_reads_differently():
    assert not official.is_official("https://evil.com\\@miamidade.gov/x")    # browser opens evil.com
    assert not official.is_official("https://user@miamidade.gov/x")          # userinfo is never needed
    assert not official.is_official("https://miamidade.gov@evil.com/x")
    assert not official.is_official("https://miami dade.gov/x")
    assert not official.is_official("https://evil.com/\t@miamidade.gov")
    assert official.is_official("https://www.miamidade.gov:443/g20?a=b@c")   # "@" in the query is fine


def test_clean_notices_drops_a_disguised_url_even_if_a_tool_returned_it():
    fake = "https://evil.com\\@miamidade.gov/x"
    notice = {"agency": "Miami-Dade County", "title": "Closure", "kind": "closure", "when": "Dec 14",
              "where": "Doral", "impact": "Avoid.", "source_url": fake}
    assert official.clean_notices([notice], {fake}) == []


def test_agency_of():
    assert official.agency_of(GOV) == "Miami-Dade County"
    assert official.agency_of("https://www.weather.gov/mfl") == "weather.gov"


def test_scan_filters_dedups_and_marks_untrusted():
    tv = StubTavily([
        {"url": GOV, "title": "G20  detours\n and closures", "content": "x" * 5000, "score": 0.7},
        {"url": GOV, "title": "duplicate", "content": "dup", "score": 0.9},
        {"url": NEWS, "title": "not a government site", "content": "n", "score": 0.9},
        {"url": WEAK, "title": "weak match", "content": "w", "score": 0.1},
        {"url": FED, "title": "Security Zone", "content": "same rule", "score": 0.8},
        {"url": FED + "-copy", "title": "Security Zone", "content": "same rule", "score": 0.8},
    ], only_for=list(official.LOCAL))
    seen, (steps, emit) = set(), collect()
    block = official.scan(tv, seen, emit)

    assert seen == {GOV, FED}                       # the same text at a second URL is dropped
    assert official.UNTRUSTED in block
    assert "G20 detours and closures" in block      # whitespace in titles is normalised
    assert NEWS not in block and WEAK not in block and "duplicate" not in block
    assert len(block) < 2500                        # snippets are cut
    assert len(tv.calls) == len(official.SCANS)
    assert all(c["include_domains"] for c in tv.calls)
    assert [k for k, _ in steps].count("search") == len(official.SCANS)


PDF = "https://floridasturnpike.com/wp-content/uploads/advisory.pdf"
THIN_RESULTS = [
    {"url": PDF, "title": "Travel advisory", "content": "short snippet", "score": 0.6},
    {"url": FED, "title": "Security Zone", "content": "also short", "score": 0.6},
]


def test_scan_reads_thin_pages_of_local_agencies():
    tv = StubTavily(THIN_RESULTS, only_for=list(official.LOCAL),
                    pages={PDF: "Northbound Turnpike closed 3 p.m. to 7 p.m. " * 100})
    seen, (steps, emit) = set(), collect()
    block = official.scan(tv, seen, emit)

    assert tv.extracted == [[PDF]]                  # the federal page is left as a snippet
    assert "Northbound Turnpike closed 3 p.m." in block and "short snippet" not in block
    assert ("read", PDF) in steps
    assert len(block) < official.PAGE_CHARS + 1500  # the page text is cut


def test_scan_keeps_snippet_when_page_cannot_be_read():
    tv = StubTavily(THIN_RESULTS, only_for=list(official.LOCAL), fail_extract=True)
    seen, (steps, emit) = set(), collect()
    block = official.scan(tv, seen, emit)

    assert "short snippet" in block and seen == {PDF, FED}
    assert any(kind == "error" for kind, _ in steps)


def test_scan_never_raises():
    seen, (steps, emit) = set(), collect()
    assert official.scan(StubTavily(fail=True), seen, emit) == ""
    assert seen == set()
    assert any(kind == "error" for kind, _ in steps)


def test_scan_with_nothing_found_returns_empty():
    seen, (_, emit) = set(), collect()
    assert official.scan(StubTavily([]), seen, emit) == ""


def test_clean_notices_keeps_only_seen_government_pages():
    notice = {"agency": "Miami-Dade County", "title": "Turnpike closed", "kind": "closure",
              "when": "Dec 14, 3-7 PM", "where": "SR 836 to Southern Blvd", "impact": "Avoid.",
              "source_url": GOV}
    raw = [
        notice,
        {**notice, "source_url": FED},                       # official, but never returned by a tool
        {**notice, "source_url": NEWS},                      # returned, but not a government site
        {**notice, "title": ""},                             # nothing to show
        {**notice, "kind": "aliens", "agency": ""},          # bad kind, missing agency
        "junk",
    ]
    cleaned = official.clean_notices(raw, {GOV, NEWS})

    assert [n["source_url"] for n in cleaned] == [GOV, GOV]
    assert cleaned[1]["kind"] == "other"
    assert cleaned[1]["agency"] == "Miami-Dade County"
    assert official.clean_notices(None, {GOV}) == []
    assert official.clean_notices("not json", {GOV}) == []
    assert len(official.clean_notices([notice] * 20, {GOV})) == official.MAX_NOTICES


def test_notice_lines():
    line = official.notice_lines([{"agency": "FAA", "title": "VIP TFR", "kind": "vip_visit",
                                   "when": "Dec 14", "where": "Miami", "impact": "Expect delays.",
                                   "source_url": "https://tfr.faa.gov/x"}])[0]
    assert "FAA: VIP TFR" in line and "(Dec 14, Miami)" in line and "(https://tfr.faa.gov/x)" in line
    assert official.notice_lines([]) == []


def test_prompt_addon_is_format_safe():
    assert "{" not in official.PROMPT_ADDON and "}" not in official.PROMPT_ADDON


def test_scan_records_when_each_page_was_fetched():
    tv = StubTavily(THIN_RESULTS, only_for=list(official.LOCAL), pages={PDF: "Northbound closed. " * 100})
    seen, checked, (_, emit) = set(), {}, collect()
    official.scan(tv, seen, emit, checked)
    assert set(checked) == {PDF, FED}
    assert all(official.checked_label(at).endswith(" ET") for at in checked.values())


def test_last_checked_is_shown_only_with_a_real_fetch_time():
    notice = {"agency": "Miami-Dade County", "title": "Turnpike closed", "kind": "closure",
              "when": "Dec 14", "where": "SR 836", "impact": "Avoid.", "source_url": GOV,
              "checked_at": "2030-01-01T00:00:00+00:00"}     # a time sent by the model is ignored
    fetched = official.clean_notices([notice], {GOV}, {GOV: "2026-12-12T19:55:00+00:00"})[0]
    assert fetched["checked_at"] == "2026-12-12T19:55:00+00:00"
    assert "Last checked Dec 12, 2:55 PM ET" in official.notice_lines([fetched])[0]

    for unknown in (official.clean_notices([notice], {GOV})[0],                 # plan made before this field
                    official.clean_notices([notice], {GOV}, {FED: "2026-12-12T19:55:00+00:00"})[0]):
        assert "checked_at" not in unknown
        assert "Last checked" not in official.notice_lines([unknown])[0]
    assert official.checked_label("yesterday") == "" and official.checked_label("2026-12-12T19:55:00") == ""
