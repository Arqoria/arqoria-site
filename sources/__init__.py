"""Collecteurs : chaque module expose collect(config) -> list[dict] (opportunités brutes)."""
import re
from html import unescape

from bs4 import BeautifulSoup


def clean_text(value: str) -> str:
    """Texte brut : retire les balises HTML, décode les entités, compacte les espaces."""
    if not value:
        return ""
    text = BeautifulSoup(unescape(str(value)), "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", text).strip()
