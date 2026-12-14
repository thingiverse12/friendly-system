"""Ordbok: svenska ordlistor med frekvenser, stoppord och enkel ordkunskap.

Tränas genom att läsa in:
  * ordlistor/sv_50k.txt    – 50 000 svenska ord med frekvenser (ordlista)
  * ordlistor/stopwords-sv.txt – svenska stoppord
  * korpusen (data/*.txt)   – räknade ord i träningstexterna
"""

import os
import re
from collections import Counter

# Enkla svenska suffix för gissad led (lemma): plural, bestämd form, genitiv
_SUFFIX = [
    "ornas", "orna", "orna", "orn", "orna",      # plural bestämd (-orna)
    "ernas", "erna", "ern",
    "arnas", "arna", "arn",
    "andes", "anden", "ande",                    # presens/particip
    "ades", "ade", "ades",
    "heterna", "heten", "heter", "het",
    "ningarna", "ningen", "ningar", "ning",
    "else", "elsen", "elser",
    "s", "na", "er", "or", "ar", "en", "et", "e", "a",
]


def ladda_ordlista(sokvag: str) -> dict[str, int]:
    """Ladda 'ord frekvens'-radfil. Returnerar {ord: frekvens}."""
    ordfrekvens: dict[str, int] = {}
    with open(sokvag, encoding="utf-8", errors="replace") as f:
        for rad in f:
            delar = rad.split()
            if len(delar) >= 2 and delar[1].isdigit():
                ordfrekvens[delar[0].lower()] = int(delar[1])
    return ordfrekvens


def ladda_stoppord(sokvag: str) -> set[str]:
    """Ladda stoppordslista (ett ord per rad)."""
    with open(sokvag, encoding="utf-8", errors="replace") as f:
        return {rad.strip().lower() for rad in f if rad.strip()}


def giss_led(ord: str) -> str:
    """Gissad led (lemma) av ett svenska ord genom enkelt suffixborttagning."""
    if len(ord) <= 3:
        return ord
    for sfx in _SUFFIX:
        if ord.endswith(sfx) and len(ord) - len(sfx) >= 3:
            return ord[: -len(sfx)]
    return ord


class Ordbok:
    """Samlad ordkunskap: korpusfrekvens + ordlistefrekvens + stoppord."""

    def __init__(self):
        self.korpus_frekvens: Counter = Counter()
        self.ordlista: dict[str, int] = {}
        self.stoppord: set[str] = set()
        self.ordlista_summa = 0
        self.ordlista_rang: dict[str, int] = {}

    # ------------------------------------------------------------------
    def ladda(self, ordlista_sokvag: str | None, stoppord_sokvag: str | None) -> None:
        if ordlista_sokvag and os.path.exists(ordlista_sokvag):
            self.ordlista = ladda_ordlista(ordlista_sokvag)
            self.ordlista_summa = sum(self.ordlista.values()) or 1
            # Rang = position i frekensordlistan (1 = vanligast)
            for i, (ord_, _) in enumerate(
                sorted(self.ordlista.items(), key=lambda kv: -kv[1]), start=1
            ):
                self.ordlista_rang[ord_] = i
        if stoppord_sokvag and os.path.exists(stoppord_sokvag):
            self.stoppord = ladda_stoppord(stoppord_sokvag)

    def rakna_korpus(self, meningar: list[list[str]]) -> None:
        """Räkna ordförekomster i träningskorpusen."""
        for mening in meningar:
            for token in mening:
                if token[0].isalnum():
                    self.korpus_frekvens[token] += 1

    # ------------------------------------------------------------------
    def korpus_rang(self, ord: str) -> int:
        """Rank i korpusen (1 = vanligast), 0 om ordet saknas."""
        if ord not in self.korpus_frekvens:
            return 0
        # Beräkna vid första frågan och cacha
        if not hasattr(self, "_korpus_rang_cache"):
            self._korpus_rang_cache = {
                w: i
                for i, w in enumerate(
                    sorted(self.korpus_frekvens, key=lambda w: -self.korpus_frekvens[w]),
                    start=1,
                )
            }
        return self._korpus_rang_cache.get(ord, 0)

    def ordkunskap(self, ord: str) -> dict:
        """Allt vi vet om ett ord: frekvenser, rang, led, stoppord m.m."""
        ord = ord.lower().strip()
        korpus_n = self.korpus_frekvens.get(ord, 0)
        ol_n = self.ordlista.get(ord, 0)
        return {
            "ord": ord,
            "led": giss_led(ord),
            "korpus_frekvens": korpus_n,
            "korpus_rang": self.korpus_rang(ord),
            "ordlista_frekvens": ol_n,
            "ordlista_rang": self.ordlista_rang.get(ord, 0),
            "stoppord": ord in self.stoppord,
            "langd": len(ord),
            "har_svenskt_alfabet": all(c in "åäö" or c.isalpha() for c in ord),
            "kend_i_ordlistan": ol_n > 0,
            "kend_i_korpus": korpus_n > 0,
        }
