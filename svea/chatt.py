"""Chattrmotor på svenska.

Svarar med en blandning av:
  * inbyggda mönster (hälsningar, frågor om Svea, hejdå …)
  * ordkunskap från ordlistan (frågor som "vad betyder X")
  * genererad text från den tränade språkmodellen, seedad med
    användarens egna innehållsord + exempelmeningar ur korpusen
"""

import random
import re

from .ngram import NgramModell, BÖRJAN
from .neural import OrdNatverk
from .ordbok import Ordbok
from .tokeniserare import normalisera, text_av_mening


class Chattrmotor:
    def __init__(self, ngram: NgramModell, nn: OrdNatverk | None,
                 ordbok: Ordbok, temperatur: float = 0.95, slump: int = 7):
        self.ngram = ngram
        self.nn = nn
        self.ordbok = ordbok
        self.temperatur = temperatur
        self.rnd = random.Random(slump)
        self._bygg_mönster()

    # ------------------------------------------------------------------
    def _bygg_mönster(self) -> None:
        S = self.rnd.choice
        self.mönster: list[tuple[re.Pattern, list[str]]] = [
            (re.compile(r"^(hej|hall[åa]|tja|tjena|hejsan|moj|tjallo|tjenare|god (morgon|kväll|dag)|tjo)[!.,]*$"),
             [S(["Hej!", "Hallå!", "Tja!", "Hejsan!", "God dag!"]) + " Hur mår du?",
              S(["Hej på dig!", "Hallå du!", "Tjena!"]) + " Vad kan jag hjälpa dig med?",
              S(["Hej!", "Hallå!"])]),

            (re.compile(r"(vem (är|ar) du|heter du|vad (är|heter) (du|svea)|vilken (ai|robot|dator) (är|du)|berätta om dig själv)"),
             ["Jag heter Svea – en helt egen, oberoende AI som tränats på svenska texter och svenska ordlistor. "
              "Allt rör sig lokalt i min kod, ingen extern tjänst.",
              "Jag är Svea. Jag är byggd från grunden i ren Python: en trigram-språkmodell, ett litet neuralt "
              "nätverk och en ordbok med 50 000 svenska ord."]),

            (re.compile(r"(vad kan du(göra|)?|kan du något|hjälp|vad gör du)"),
             ["Jag kan generera svensk text, svara på enkla frågor, förklara ord från ordlistan och chatta "
              "med dig. Prova: \"vad betyder kärlek\" eller \"berätta om skogen\".",
              "Jag kan: skriva text (generera), lära känna ord (undersök), och prata (chatta). "
              "Allt är tränat på 13 svenska böcker och en ordlista med 50 000 ord."]),

            (re.compile(r"(hur mår du|hur har du det|hur är det med dig)"),
             [S(["Jag mår bra – alla mina vikter ligger precis där jag lämnade dem.",
                "Toppen! Jag har just räknat igenom 400 000 svenska ord och det gick smidigt.",
                "Bra tack! Min språkmodell snurrar glatt. Hur mår du?"])]),

            (re.compile(r"(tack|tusen tack|tack så mycket|bra jobbat)"),
             [S(["Varsågod!", "Inga problem!", "Det var roligt att hjälpa till!"])]),

            (re.compile(r"(hejdå|adj[öo]|bye|vi ses|hej d[åa])"),
             [S(["Hejdå och ha en trevlig dag!", "Adjö! Kom gärna tillbaka och prata mer svenska.",
                "Hej då! Jag ska fortsätta läsa mina böcker."])]),

            (re.compile(r"(är du (riktig|en människa|människa|livegen)|kan du tänka|är du smart)"),
             [S(["Jag är lika riktig som mina siffror – och det räcker gott för att prata svenska.",
                "Jag är ett program, men mina meningar kommer från riktiga svenska böcker."])]),
        ]

    # ------------------------------------------------------------------
    def _innehallsord(self, text: str) -> list[str]:
        """Ord i användarens text som finns i korpusen och inte är stoppord."""
        ord_ = re.findall(r"[\wåäöé']+", normalisera(text))
        ut = []
        for w in ord_:
            if w in self.ordbok.stoppord:
                continue
            if w in self.ngram.ord_index:
                ut.append(w)
            elif len(w) > 4:  # försök med ordled/rot
                led = w.rstrip("nsaer")  # grov avledning
                if led in self.ngram.ord_index:
                    ut.append(led)
        # Längst ord först (mer specifika), sedan slump
        ut.sort(key=lambda w: -len(w))
        return ut

    def _genererat_svar(self, fraga: str) -> str:
        """Generera svar seedat med användarens innehållsord."""
        ord_ = self._innehallsord(fraga)
        delar: list[str] = []

        # 1) exempelmening ur korpusen som nämner ett av orden
        for w in ord_[:2]:
            exempel = self.ngram.exempelmeningar(w, antal=1)
            if exempel:
                mening = exempel[0]
                # korta ner långa meningar (utan att lämna öppna skiljetecken)
                if len(mening) > 28:
                    mening = [t for t in mening[:28]
                              if t not in (",", ";", ":", "—", "–")] + ["."]
                delar.append(text_av_mening(mening))
                break

        # 2) en genererad mening (språkmodellen), inledd med användarens ord
        if ord_:
            seed = ord_[0] if ord_[0] in self.ngram.uni else None
            start = [seed] if seed else None
        else:
            start = None
        genererad = self.ngram.generera(start=start, max_ord=34,
                                        temperatur=self.temperatur, slumla=self.rnd)
        if genererad:
            delar.append(text_av_mening(genererad))

        if not delar:
            slump = self.ngram.slump_mening(self.rnd)
            delar.append(text_av_mening(slump) if slump else "…")
        return " ".join(delar[:2])

    def _svar_pa_betydelse(self, ord_: str) -> str:
        fakta = self.ordbok.ordkunskap(ord_)
        if not fakta["kend_i_korpus"] and not fakta["kend_i_ordlistan"]:
            return (f"\"{ord_}\" finns varken i min korpus eller min ordlista – "
                    f"där kan jag inte gissa på en betydelse.")
        delar = [f"\"{fakta['ord']}\" har ledet \"{fakta['led']}\"."]
        if fakta["ordlista_rang"]:
            delar.append(f"I min ordlista ligger det på plats {fakta['ordlista_rang']} "
                         f"(frekvens {fakta['ordlista_frekvens']}).")
        if fakta["korpus_rang"]:
            delar.append(f"I mina 13 böcker förekommer det {fakta['korpus_frekvens']} gånger "
                         f"(plats {fakta['korpus_rang']}).")
        exempel = self.ngram.exempelmeningar(fakta["ord"], antal=1)
        if exempel:
            delar.append("Här är ordet i användning: " + text_av_mening(exempel[0]))
        else:
            nästa = self.ngram.vanligaste_nasta(fakta["led"], antal=3)
            if nästa:
                delar.append("Det följs ofta av: " + ", ".join(w for w, _ in nästa) + ".")
        return " ".join(delar)

    # ------------------------------------------------------------------
    def svar(self, fraga: str) -> str:
        """Huvudmetod: ta emot en svensk fråga, returnera ett svar."""
        fraga = fraga.strip()
        if not fraga:
            return "Säg något så svarar jag!"
        ren = normalisera(fraga).rstrip("!?.…,").strip()

        # 1) inbyggda mönster
        for mönster, svar in self.mönster:
            if mönster.search(ren):
                return self.rnd.choice(svar)

        # 2) "vad betyder X" / "vad är X"
        m = re.search(
            r"(?:vad (?:betyder|är|menar)|förklara|hur (?:används|säger man))"
            r"\s+(?:ordet|begreppet)?\s*(?P<ord>[\wåäö]+)", ren)
        if m:
            return self._svar_pa_betydelse(m.group("ord"))

        # 3) berätta om X
        m = re.search(r"(ber[äa]tta|fort[äa]ll|skriv|berätta om)\s+(?:om|något om|lite om)?\s*(.*)", ren)
        if m:
            return self._genererat_svar(m.group(2) or fraga)

        # 4) allmän fråga eller påstående → genererat svar seedat med innehållsord
        if "?" in fraga or ren.split()[0] in ("vad", "var", "vem", "när", "hur", "varför", "vilken", "vilka"):
            ord_ = self._innehallsord(fraga)
            if ord_:
                fakta = self.ordbok.ordkunskap(ord_[0])
                bit = f"Jag kan inte slå fast det säkert, men \"{ord_[0]}\" "
                if fakta["korpus_frekvens"]:
                    bit += f"finns {fakta['korpus_frekvens']} gånger i mina böcker. "
                else:
                    bit += "finns i min ordlista. "
                return bit + self._genererat_svar(fraga)
            return self._genererat_svar(fraga)

        # 5) fallback: genererat svar
        return self._genererat_svar(fraga)
