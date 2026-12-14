"""Svensk tokenisering.

Delar upp text i meningar och varje mening i ord + skiljetecken.
Hanterar särskilt svenska bokstäver (å, ä, ö), citattecken som
»…« och “…”, bindestreck, tankstreck och ellips.
"""

import re
import unicodedata

# Ord = bokstäver/siffror, ev. med apostrock/inuti (t.ex. "Kierkegaards",
# "d'Artagnan"). Underskifts utelämnas.
_ORD_RE = re.compile(r"[0-9A-Za-zÅÄÖåäöÉéÜüÀàÊê]+(?:['’][0-9A-Za-zÅÄÖåäöÉéÜü]+)*")

# Meningsslutande tecken
_SLUT_TECKEN = ".!?…"

# Inre skiljetecken som bevaras som egna token (gör genererad text läsbar)
_INRE_TECKEN = {",", ";", ":", "–", "—"}

# Skräp som inte ska träna modellen: sidnummer, engelska rester m.m.
_SKRAP = {
    "gutenberg", "ebook", "www", "http", "https", "project", "pgdp",
    "produced", "title", "author", "release", "language", "credits",
}


def _skrap(token: str) -> bool:
    """True om token är skräp som ska hoppas över."""
    if token in _SKRAP:
        return True
    if token.isdigit() and (set(token) <= {"0"} or len(token) >= 5):
        return True
    return False


def normalisera(text: str) -> str:
    """NFC-normalisera, ta bort BOM och göra gemener (åäö bevaras)."""
    text = unicodedata.normalize("NFC", text)
    text = text.lstrip("\ufeff")
    return text.lower()


def dela_meningar(text: str) -> list[list[str]]:
    """Dela text i meningar. Returnerar lista av tokenlistor,
    där varje mening inkluderar sitt avslutande skiljetecken (".", "!" eller "?")."""
    text = normalisera(text)

    # Normalisera tankstreck/ellips till vanliga tecken
    text = text.replace("…", ".").replace("...", ".")
    text = re.sub(r"[-‐‑‒–—―]{2,}", " , ", text)  # tankstreck ->, (behålls som inre tecken)
    # Ta bort citattecken helt (»« " ” ' m.fl.) – men bevara apostrock i ord
    text = re.sub(r"[»«“”„′″'\"]+", " ", text)

    meningar: list[list[str]] = []
    buffert: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in _SLUT_TECKEN:
            # Undvik att dela på punkt i decimaltal ("3.14") och förkortningar
            före, efter = text[i - 1] if i > 0 else "", text[i + 1] if i + 1 < n else ""
            if ch == "." and före.isdigit() and efter.isdigit():
                buffert.append(".")
                i += 1
                continue
            if buffert:
                buffert.append(".")
                meningar.append(buffert)
                buffert = []
            i += 1
            # Hoppa över ev. whitespace/tecken efter meningslut
            while i < n and text[i] in " \t\n»«”“\"":
                i += 1
            continue
        if ch.isalpha() or ch.isdigit():
            m = _ORD_RE.match(text, i)
            if m:
                if not _skrap(m.group(0)):
                    buffert.append(m.group(0))
                i = m.end()
                continue
        if ch in _INRE_TECKEN:
            buffert.append(ch)
        # allt annat (blanksteg, nya rader, okända tecken) hoppas över
        i += 1

    if buffert:
        # Ofullständig sista mening – behåll ändå
        buffert.append(".")
        meningar.append(buffert)

    return [m for m in meningar if any(t[0].isalnum() for t in m)]


def rensa_mening(mening: list[str]) -> list[str]:
    """Ta bort inre skiljetecken i början/slut, dubbla kommatecken osv."""
    ut: list[str] = []
    for t in mening:
        if t in _INRE_TECKEN and (not ut or ut[-1] in _INRE_TECKEN):
            continue
        ut.append(t)
    while ut and ut[-1] in _INRE_TECKEN:
        ut.pop()
    return ut


def text_av_mening(mening: list[str]) -> str:
    """Slå ihop en tokenlista till läsbar svensk text med versal begynnelsebokstav."""
    delar = []
    for t in mening:
        if delar and delar[-1] in (",", ";", ":") and not t[0].isalnum():
            delar[-1] = t
        elif delar and delar[-1] in (",", ";", ":"):
            delar.append(" " + t)
        elif not delar:
            delar.append(t)
        elif t in (",", ";", ":"):
            delar.append(t)
        elif t in (".", "!", "?"):
            delar.append(t)
        elif delar[-1].endswith((".", "!", "?")):
            delar.append(" " + t)
        else:
            delar.append(" " + t)
    s = "".join(delar).strip()
    if s:
        s = s[0].upper() + s[1:]
    return s
