"""Static HTML parsing. Nothing is executed or loaded from the page."""
import re
from bs4 import BeautifulSoup

MAX_CHARS = 2_000_000
BLOCKS = ["p", "li", "button", "a", "label", "h1", "h2", "h3", "h4", "span", "small", "div", "td", "strong", "em"]

def parse(html):
    if not isinstance(html, str) or not html.strip():
        raise ValueError("No HTML provided.")
    if len(html) > MAX_CHARS:
        raise ValueError("HTML is larger than 2 MB.")
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "template", "noscript", "svg"]):
        tag.decompose()
    return soup

def selector(tag):
    parts = []
    while tag is not None and tag.name not in (None, "[document]"):
        if tag.get("id"):
            parts.append(f"{tag.name}#{tag['id']}")
            break
        n = len(tag.find_previous_siblings(tag.name)) + 1
        parts.append(f"{tag.name}:nth-of-type({n})")
        tag = tag.parent
    return " > ".join(reversed(parts[:5]))

def clean(text):
    return re.sub(r"\s+", " ", text).strip()

def blocks(soup):
    """Innermost text elements, so each sentence is reported once."""
    seen = set()
    for tag in soup.find_all(BLOCKS):
        if tag.find(["p", "li", "div", "button", "label", "h1", "h2", "h3", "td"]):
            continue
        text = clean(tag.get_text(" "))
        if 2 < len(text) <= 600 and text not in seen:
            seen.add(text)
            yield tag, text

def inline_style(tag):
    return (tag.get("style") or "").replace(" ", "").lower()
