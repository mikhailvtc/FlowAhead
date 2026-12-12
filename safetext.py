"""Make model- and web-provided text safe to place inside the app's own Markdown and HTML.

The plan's text comes from Claude, which read web pages. A page could try to smuggle a link or an image
into that text; an image would even load from a third-party server in the visitor's browser. So text is
shown literally, and the only links on screen are the ones the app builds itself from tool-returned URLs.
"""

from __future__ import annotations

import re

_MD_SPECIAL = re.compile(r"([\\`*_\[\]()<>!#$~|])")
_LINK_PARTS = re.compile(r"([\[\]<])")


def md(text) -> str:
    """Escape every Markdown control character: the text renders exactly as written."""
    return _MD_SPECIAL.sub(r"\\\1", str(text or ""))


def soft(text) -> str:
    """Keep simple formatting (bold, lists) but make links, images and HTML impossible."""
    return _LINK_PARTS.sub(r"\\\1", str(text or ""))


def link_url(url) -> str:
    """A URL that cannot end a Markdown link early."""
    return str(url or "").replace(" ", "%20").replace("(", "%28").replace(")", "%29").replace("<", "%3C").replace(">", "%3E")


def flat(text) -> str:
    """Collapse whitespace: a blank line inside an HTML block would end the block."""
    return " ".join(str(text or "").split())
