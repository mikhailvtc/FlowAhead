"""Tests for safetext.py: model and web text must not be able to add links, images or HTML."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from safetext import flat, link_url, md, soft  # noqa: E402


def test_md_defuses_links_images_and_math():
    out = md("t](http://evil.example) ![i](http://evil.example/p.png) $40-60$ *x* <b>")
    for raw in ("](", "![", "$4", "*x*", "<b>"):
        assert raw not in out.replace("\\" + raw[0], "")     # every control character is escaped
    assert md("Lot 70 (remote)") == "Lot 70 \\(remote\\)"
    assert md(None) == ""


def test_soft_keeps_bold_but_breaks_links():
    out = soft("**Plan** see [here](http://evil.example) ![p](http://evil.example/p.png) <img>")
    assert "**Plan**" in out
    assert "\\[here\\]" in out and "!\\[p\\]" in out and "\\<img>" in out    # brackets and < are escaped


def test_link_url_cannot_close_the_link_early():
    assert link_url("https://a.gov/x (1).pdf") == "https://a.gov/x%20%281%29.pdf"
    assert ")" not in link_url("https://a.gov/a)b") and " " not in link_url("https://a.gov/a b")


def test_flat_removes_blank_lines():
    assert flat("Peak wave.\n\nAbout 65,000 fans.") == "Peak wave. About 65,000 fans."
