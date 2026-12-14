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


# Ord som bara hör hemma i själva beställningen ("berätta en historia …")
# och aldrig får bli ämne i en berättelse
BEGÄRANS_ORD = {
    "berätta", "berättelse", "berättelsen", "saga", "sagan", "historia",
    "historien", "skriv", "skriva", "dikt", "dikten", "diktning", "poem",
    "vers", "visa", "lyrik", "kan", "du", "mig", "gärna", "snälla",
    "lite", "något", "en", "ett", "om", "till", "för", "och", "betyder",
    "menar", "förklara", "hur", "säger", "man", "vad",
    # vanliga ifyllnadsord som aldrig blir ämne i en berättelse
    "tur", "roligt", "roliga", "kul", "bra", "här", "idag", "igen",
    "gång", "gånger", "sätt", "saker", "sak", "vis", "mycket", "bara",
    "just", "tycker", "tycker", "någonting", "ngt", "grejer", "del",
}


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

            (re.compile(r"(ber[äa]tta (en|ett)? ?(historia|saga|ber[äa]ttelse|skymning|eventyr)"
                        r"|kan du ber[äa]tta)"),
             ["__HISTORIA__"]),

            (re.compile(r"(skriv (en|ett)? ?(dikt|diktning|poem|vers|visa)|skriv poesi)"),
             ["__DIKT__"]),

            (re.compile(r"^(ja|nej|okej|ok|aha|hmm|mm|japp|precis|fortsätt|fortsätt mer|mer)[!?.]*$"),
             [S(["Ja!", "Uppenbart.", "Just det."]) + " " + S(["Vad mer vill du veta?",
                "Ska jag berätta mer?", "Fråga mig något annat!"])]),

            (re.compile(r"\bjag\b.*\b(trött|ledsen|ensam|orkar inte|nere|sjuk|glad|lycklig|kärleksfull|sulten)\b"),
             ["Det låter som en lång dag. Vill du att jag berättar en historia så du kan slappna av?",
              "Jag förstår. Här finns alltid en bok att luta sig mot – berätta gärna mer, jag lyssnar.",
              "Det är bra att säga högt. Ska jag skriva en liten dikt för att lyfta humöret?"]),

            (re.compile(r"(jag mår (bra|topp|mycket bra|jättebra|utmärkt)"
                        r"|det (går|har gått|blivit) bra"
                        r"|jag har det bra|allt är bra)"),
             ["Vad härligt att höra! Då är dagen på rätt spår. Vad har du gjort som var bra?",
              "Toppen! Glada dagar är guld värda. Vad har du för resten av dagen?",
              "Bra att höra! En bra dag förtjänar en bra fortsättning – vad ska du göra härnäst?"]),
        ]

    # ------------------------------------------------------------------
    def _innehallsord(self, text: str) -> list[str]:
        """Ord i användarens text som finns i korpusen och inte är stoppord."""
        ord_ = re.findall(r"[\wåäöé']+", normalisera(text))
        ut = []
        for w in ord_:
            if w in self.ordbok.stoppord or w in BEGÄRANS_ORD:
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

    def _beratta_historia(self, fraga: str) -> str:
        """Generera en helt egen liten historia (3–5 sammanhängande meningar)."""
        ord_ = self._innehallsord(fraga)
        amne = ord_[0] if ord_ else None
        antal = self.rnd.randint(3, 4)
        stycke = self.ngram.generera_stycke(antal_meningar=antal, amne=amne,
                                            temperatur=0.75, slumla=self.rnd,
                                            max_ord_per_mening=26, topp_k=30)
        text = " ".join(text_av_mening(m) for m in stycke)
        inled = self.rnd.choice(["Visst, här är en liten historia!",
                                 "Så här går det till:", "Hör på:"])
        if amne:
            inled += f" En berättelse om {amne}:"
        return f"{inled} {text}"

    def _skriv_dikt(self, fraga: str) -> str:
        """Generera en liten dikt: fyra korta versrader."""
        ord_ = self._innehallsord(fraga)
        amne = ord_[0] if ord_ else None
        rader = []
        for i in range(4):
            start = [amne] if (amne and i % 2 == 0) else None
            m = self.ngram.generera(start=start, max_ord=self.rnd.randint(6, 10),
                                    temperatur=1.0, slumla=self.rnd,
                                    topp_k=30, upprepning=4)
            rad = text_av_mening(m).rstrip(".!?")
            if rad:
                rader.append(rad)
        dikt = "\n      ".join(rader)
        inled = self.rnd.choice(["Här är en dikt åt dig:", "Så här låter en vers:"])
        return f"{inled}\n      {dikt}"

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
                val = self.rnd.choice(svar)
                if val == "__HISTORIA__":
                    return self._beratta_historia(fraga)
                if val == "__DIKT__":
                    return self._skriv_dikt(fraga)
                return val

        # 1b) "jag heter X" – använd namnet!
        m = re.search(r"^jag heter ([\wåäö]+)", ren)
        if m:
            namn = m.group(1).capitalize()
            return self.rnd.choice([
                f"Vad kul att träffas, {namn}! Jag heter Svea. Vad vill du prata om?",
                f"Trevligt att träffas, {namn}! Hur har du det idag?",
                f"{namn} – vad fint! Jag är Svea, en egen AI som gillar svenska. Vad gör du idag?",
            ])

        # 2) "vad betyder X" / "vad är X" – bara när frågan ÄR just det
        #    (inte "vad är meningen med livet" osv.)
        m = re.search(
            r"^(?:vad (?:betyder|är|menar)|förklara|hur (?:används|säger man))"
            r"\s+(?:ordet\s+|begreppet\s+)?(?P<ord>[\wåäö]+)$", ren)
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
                inled = self.rnd.choice([
                    "Låt mig se vad jag har läst om det:",
                    "Mina böcker säger så här:",
                    "Här är mina tankar:",
                    "Jag tänker på det så här:",
                ])
                return inled + " " + self._genererat_svar(fraga)
            return self._genererat_svar(fraga)

        # 5) vanligt påstående ("jag mår bra", "det är fint vädret" …)
        #    → ERKÄNNA + kort reflektion + följdfråga (riktig konversation,
        #    inte lös korpustext)
        return self._pastsattesvar(fraga)

    def _pastsattesvar(self, fraga: str) -> str:
        """Svar på ett vanligt påstående: erkännande + reflektion + följdfråga."""
        ord_ = self._innehallsord(fraga)
        delar = [self.rnd.choice([
            "Det förstår jag.",
            "Jag hör vad du säger.",
            "Vad intressant.",
            "Så sant, så sant.",
            "Det låter som något riktigt.",
        ])]

        # kort reflektion (max ~16 ord) som anknyter till deras ord
        if ord_:
            exempel = self.ngram.exempelmeningar(ord_[0], antal=1)
            if exempel and self.rnd.random() < 0.6:
                mening = exempel[0]
                if len(mening) > 16:
                    mening = [t for t in mening[:16]
                              if t not in (",", ";", ":", "—", "–")] + ["."]
                delar.append(text_av_mening(mening))
            else:
                kort = self.ngram.generera(start=[ord_[0]], max_ord=16,
                                           temperatur=0.8, slumla=self.rnd,
                                           topp_k=30)
                if kort:
                    delar.append(text_av_mening(kort))

        # alltid en följdfråga så samtalet går vidare
        delar.append(self.rnd.choice([
            "Berätta mer!",
            "Vad hände sedan?",
            "Hur gick det vidare?",
            "Vad mer har du gjort idag?",
            "Vad tycker du om det?",
        ]))
        return " ".join(delar)
