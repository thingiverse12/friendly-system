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


def _las_ordfil(sokvag: str) -> dict[str, int]:
    """Läst en enskild ordlistefil. Stöder flera format:
      * 'ord frekvens'  (sv_50k.txt, sv_full.txt, talbanken-frekvens.txt)
      * ett ord per rad  (swedish-words.txt)
      * hunspell-dic     (swedish-dictionary.dic, 'ord/flaggor')
    """
    with open(sokvag, encoding="utf-8", errors="replace") as f:
        rader = [rad.strip() for rad in f if rad.strip()]
    if not rader:
        return {}

    # Hunspell-dic: första raden är ofta bara ett tal (antal poster)
    if sokvag.endswith(".dic"):
        if rader[0].isdigit():
            rader = rader[1:]
        ut: dict[str, int] = {}
        for rad in rader:
            ord_ = rad.split("/", 1)[0].strip().lower()
            if ord_ and " " not in ord_ and ord_[0].isalnum():
                ut[ord_] = 1
        return ut

    # Frekensformat mot normalt: om ≥80 % av raderna har 'ord tal'
    frek_rader = sum(
        1 for rad in rader
        if len(rad.split()) >= 2 and rad.split()[1].isdigit()
    )
    ut = {}
    if frek_rader >= 0.8 * len(rader):
        for rad in rader:
            delar = rad.split()
            if len(delar) >= 2 and delar[1].isdigit():
                w = delar[0].lower()
                if " " not in w:
                    ut[w] = int(delar[1])
    else:
        for rad in rader:
            w = rad.lower()
            if " " not in w and w[0].isalnum():
                ut[w] = 1
    return ut


def ladda_alla_ordlistor(katalog: str) -> tuple[dict[str, int], list[tuple[str, int]]]:
    """Ladda ALLA ordlistor i en katalog och slå ihop dem.

    Samma ord i flera listor slås ihop med det HÖGSTA frekensvärdet
    (så att överlappande källor inte dubbelräknas).
    Returnerar (sammanslagen {ord: värde}, [(fil, antal ord), ...]).
    """
    if not os.path.isdir(katalog):
        raise FileNotFoundError(f"hittar ingen ordlistekatalog: {katalog}")
    sammanslaget: dict[str, int] = {}
    per_fil: list[tuple[str, int]] = []
    for namn in sorted(os.listdir(katalog)):
        if not (namn.endswith(".txt") or namn.endswith(".dic")):
            continue
        if namn.lower().startswith("stopwords"):
            continue  # stoppord laddas separat
        delar = _las_ordfil(os.path.join(katalog, namn))
        for w, n in delar.items():
            if n > sammanslaget.get(w, 0):
                sammanslaget[w] = n
        per_fil.append((namn, len(delar)))
    return sammanslaget, per_fil


def ladda_ordlista(sokvag: str) -> dict[str, int]:
    """Ladda en enskild 'ord frekvens'-fil (kompatibilitet)."""
    return _las_ordfil(sokvag)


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
        """Ladda ordlista. `ordlista_sokvag` kan vara en fil ELLER en katalog
        med alla ordlistor (då slås de ihop)."""
        self.ordlista_per_fil: list[tuple[str, int]] = []
        if ordlista_sokvag and os.path.isdir(ordlista_sokvag):
            self.ordlista, self.ordlista_per_fil = ladda_alla_ordlistor(ordlista_sokvag)
        elif ordlista_sokvag and os.path.exists(ordlista_sokvag):
            self.ordlista = ladda_ordlista(ordlista_sokvag)
            self.ordlista_per_fil = [(os.path.basename(ordlista_sokvag),
                                      len(self.ordlista))]
        else:
            self.ordlista = {}
        self.ordlista_summa = sum(self.ordlista.values()) or 1
        # Rang = position i den sammanslagna ordlistan (1 = vanligast)
        self.ordlista_rang = {
            ord_: i
            for i, (ord_, _) in enumerate(
                sorted(self.ordlista.items(), key=lambda kv: -kv[1]), start=1
            )
        }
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
