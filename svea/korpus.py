"""Inläsning och städning av svensk korpus (böcker, artiklar m.m.)."""

import os
import re

from .tokeniserare import dela_meningar

_START_RE = re.compile(r"\*\*\*\s*START OF (THIS|THE) PROJECT GUTENBERG", re.I)
_END_RE = re.compile(
    r"(\*\*\*\s*END OF (THIS|THE) PROJECT GUTENBERG|^End of the Project Gutenberg)",
    re.I | re.M,
)


def stada_gutenberg(text: str) -> str:
    """Ta bort Project Gutenbergs licensrubriker och produktionsnoteringar."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    m = _START_RE.search(text)
    if m:
        text = text[m.end():]
    m = _END_RE.search(text)
    if m:
        text = text[:m.start()]
    return text.strip()


def ladda_katalog(sokvag: str) -> list[tuple[str, list[list[str]]]]:
    """Ladda alla .txt-filer i en katalog. Returnerar [(filnamn, meningar)]."""
    if not os.path.isdir(sokvag):
        raise FileNotFoundError(f"hittar ingen katalog: {sokvag}")
    resultat = []
    for namn in sorted(os.listdir(sokvag)):
        if not namn.endswith(".txt"):
            continue
        with open(os.path.join(sokvag, namn), encoding="utf-8", errors="replace") as f:
            text = stada_gutenberg(f.read())
        meningar = dela_meningar(text)
        if meningar:
            resultat.append((namn, meningar))
    return resultat


def platt(meningar_liste: list[list[list[str]]]) -> list[list[str]]:
    """Platta ut lista av meningssamlingar till en enda lista av meningar."""
    ut: list[list[str]] = []
    for meningar in meningar_liste:
        ut.extend(meningar)
    return ut
