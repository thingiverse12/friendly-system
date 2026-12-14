"""Trigram-språkmodell tränad på svenska texter.

Metod: interpolerad absolut utjämning (absolute discounting) med
backoff mellan nivåerna:

    P3(z|x,y) = max(c3(x,y,z)-D, 0)/c2(x,y) + λ2(x,y) · P2(z|y)
    P2(z|y)   = max(c2(y,z)-D, 0)/c1(y)     + λ1(y)   · P1(z)
    P1(z)     = (c1(z) + α·P_ordlista(z)) / (N + α)

P_ordlista hämtas från den svenska ordlistan (50 000 ord med
frekvenser) – modellen tränas alltså BÅDE på svenska texter OCH på
ordlistan.
"""

import math
import random
from collections import Counter

BÖRJAN = "<början>"


class NgramModell:
    def __init__(self, n: int = 3, utjamning: float = 0.75, ordlista_alph: float = 5000.0):
        if n != 3:
            raise ValueError("endast trigram (n=3) stöds")
        self.n = n
        self.D = utjamning
        self.alpha = ordlista_alph
        self.uni: Counter = Counter()
        self.bi: dict[str, Counter] = {}
        self.tri: dict[tuple[str, str], Counter] = {}
        self.meningar: list[list[str]] = []
        self.ord_index: dict[str, list[int]] = {}
        self.plist: dict[str, float] = {}
        self.vocab: list[str] = []
        self.stoppord_set: set[str] = set()
        self.antal_token = 0
        self.stats: dict = {}

    # ------------------------------------------------------------------
    # Träning
    # ------------------------------------------------------------------
    def trana(self, meningar: list[list[str]],
              ordlista: dict[str, int] | None = None,
              ordlista_summa: int = 0,
              stoppord: set[str] | None = None) -> None:
        """Träna på en lista av meningar (tokenlistor)."""
        self.meningar = meningar
        self.stoppord_set = set(stoppord or ())

        # Satsström: två <början> före varje mening (varje mening slutar med . ! ?)
        ström: list[str] = []
        for mening in meningar:
            ström.append(BÖRJAN)
            ström.append(BÖRJAN)
            ström.extend(mening)

        uni, bi, tri = self.uni, self.bi, self.tri
        u = v = BÖRJAN
        for w in ström:
            uni[w] += 1
            bi.setdefault(u, Counter())[v] += 1
            tri.setdefault((u, v), Counter())[w] += 1
            u, v = v, w
        self.antal_token = sum(uni.values())

        self.vocab = sorted(uni)
        self._bygg_ordlista_prior(ordlista or {}, ordlista_summa)

        # Meningsindex för att hitta exempelmeningar (används av chatten)
        for i, mening in enumerate(meningar):
            for token in set(mening):
                if token[0].isalnum():
                    lst = self.ord_index.setdefault(token, [])
                    if len(lst) < 30:
                        lst.append(i)

        self.stats = {
            "meningar": len(meningar),
            "token": self.antal_token,
            "unika_ord": len(uni),
            "unika_bigram": sum(len(c) for c in bi.values()),
            "unika_trigram": sum(len(c) for c in tri.values()),
            "unika_kontexter_bi": len(bi),
            "unika_kontexter_tri": len(tri),
            "ordlista_ord_i_vokabulär": len(self.plist),
        }

    def _bygg_ordlista_prior(self, ordlista: dict[str, int], summa: int) -> None:
        if not ordlista:
            return
        if not summa:
            summa = sum(ordlista.values()) or 1
        prior = {w: c / summa for w, c in ordlista.items() if w in self.uni}
        tot = sum(prior.values())
        if tot > 0:
            self.plist = {w: v / tot for w, v in prior.items()}
        self.stats["ordlista_ord_i_vokabulär"] = len(self.plist)

    # ------------------------------------------------------------------
    # Sannolikheter
    # ------------------------------------------------------------------
    def p1(self, w: str) -> float:
        c = self.uni.get(w, 0)
        return (c + self.alpha * self.plist.get(w, 0.0)) / (self.antal_token + self.alpha)

    def p2(self, w: str, v: str) -> float:
        """P(w | v) – v är senaste ordet."""
        c1v = self.uni.get(v, 0)
        if c1v == 0:
            return self.p1(w)
        c2 = self.bi.get(v)
        cw = c2.get(w, 0) if c2 else 0
        n1 = len(c2) if c2 else 0
        lam = self.D * n1 / c1v
        return max(cw - self.D, 0.0) / c1v + lam * self.p1(w)

    def p3(self, w: str, u: str, v: str) -> float:
        """P(w | u, v) – v är senaste ordet, u ordet före dess."""
        cnt = self.tri.get((u, v))
        c3 = cnt.get(w, 0) if cnt else 0
        c2uv = self.bi.get(u, {}).get(v, 0) if u in self.bi else 0
        if c2uv == 0:
            return self.p2(w, v)
        n1 = len(cnt) if cnt else 0
        lam = self.D * n1 / c2uv
        return max(c3 - self.D, 0.0) / c2uv + lam * self.p2(w, v)

    # ------------------------------------------------------------------
    # Generering
    # ------------------------------------------------------------------
    TECKEN = {".", "!", "?", ",", ";", ":", "–", "—"}

    def kandidater(self, u: str, v: str, topp_unigram: int = 300,
                   min_frekens: int = 3) -> list[str]:
        """Kandidatmängd för nästa ord: trigram-kontext + bigram + vanliga ord.

        `min_frekens`: ord som förekommer färre gånger än så i korpusen
        utesluts (hälplxord släpps inte in i genererad text) – skiljetecken
        alltid tillåtna.
        """
        mängd: set[str] = set()
        cnt = self.tri.get((u, v))
        if cnt:
            mängd.update(cnt)
        cnt2 = self.bi.get(v)
        if cnt2:
            mängd.update(cnt2)
        if topp_unigram:
            mängd.update(w for w, _ in self.uni.most_common(topp_unigram))
        mängd.discard(BÖRJAN)
        if min_frekens > 1:
            mängd = {w for w in mängd
                     if w in self.TECKEN or self.uni.get(w, 0) >= min_frekens}
        return list(mängd)

    def generera(self, start: list[str] | None = None, max_ord: int = 60,
                 temperatur: float = 1.0, slumla: random.Random | None = None,
                 stoppa_vid_punkt: bool = True, topp_k: int = 40,
                 upprepning: int = 6) -> list[str]:
        """Generera svensk text med top-k-sampling och upprepningsstraff.

        `start`     = valfria inledande token
        `topp_k`    = sampling sker bara bland de k mest sannolika orden
        `upprepning` = senaste N orden straffas (upprepning undviks)
        """
        rnd = slumla or random
        ctx: list[str] = [BÖRJAN, BÖRJAN]
        ut: list[str] = []
        if start:
            for w in start[-2:]:
                if w in self.uni:
                    ctx.append(w)
                    ut.append(w)
        for _ in range(max_ord):
            u, v = ctx[-2], ctx[-1]
            kand = self.kandidater(u, v)
            if not kand:
                break

            # unika kontexter (c2<2) litar vi inte på – använd bigramnivån
            c2uv = self.bi.get(u, {}).get(v, 0) if u in self.bi else 0
            if c2uv < 2:
                vikter = [max(self.p2(w, v), 1e-12) for w in kand]
            else:
                vikter = [max(self.p3(w, u, v), 1e-12) for w in kand]

            # skiljeteckensregler: aldrig "…!," eller ".." eller ",."
            if ut:
                före = ut[-1]
                tillåtna = None
                if före in (".", "!", "?"):
                    tillåtna = lambda w: w[0].isalnum()      # bara ord efter meningslut
                elif före in (",", ";", ":"):
                    tillåtna = lambda w: w[0].isalnum() or w in ("–", "—")
                if tillåtna:
                    par = [(w, p) for w, p in zip(kand, vikter) if tillåtna(w)]
                    if par:
                        kand, vikter = [p[0] for p in par], [p[1] for p in par]

            # upprepningsstraff: senaste orden får lägre vikt
            if upprepning and ut:
                nyligen = set(ut[-upprepning:])
                vikter = [p * (0.3 if w in nyligen else 1.0)
                          for w, p in zip(kand, vikter)]

            # temperatur
            if temperatur != 1.0:
                vikter = [p ** (1.0 / temperatur) for p in vikter]

            # topp-k: behåll bara de k mest sannolika
            if topp_k and len(kand) > topp_k:
                rang = sorted(range(len(kand)), key=lambda i: -vikter[i])[:topp_k]
                kand = [kand[i] for i in rang]
                vikter = [vikter[i] for i in rang]

            total = sum(vikter)
            r = rnd.random() * total
            akk = 0.0
            val = kand[-1]
            for w, p in zip(kand, vikter):
                akk += p
                if r <= akk:
                    val = w
                    break
            if val == BÖRJAN:
                break
            if not ut and not val[0].isalnum():
                # börja aldrig en mening med skiljetecken
                val = next((w for w in kand if w[0].isalnum()), None)
                if val is None:
                    break
            ut.append(val)
            ctx.append(val)
            if stoppa_vid_punkt and val in (".", "!", "?"):
                if len(ut) >= 8 and rnd.random() < 0.75:
                    break
        return ut

    def generera_stycke(self, antal_meningar: int = 4, start: list[str] | None = None,
                        amne: str | None = None, temperatur: float = 0.85,
                        slumla: random.Random | None = None,
                        max_ord_per_mening: int = 40,
                        topp_k: int = 40) -> list[list[str]]:
        """Generera ett helt stycke: flera sammanhängande meningar.

        Varje mening fortsätter från de två sista orden i föregående
        mening, så att texten får sammanhang. `amne` sätter inledningen.
        """
        rnd = slumla or random
        stycke: list[list[str]] = []
        frö: list[str] | None = None
        if amne and amne in self.uni:
            frö = [amne]
        elif start:
            frö = [w for w in start if w in self.uni][:2] or None

        for i in range(antal_meningar):
            # lite varierande temperatur gör texten mer naturlig
            temp = temperatur + (0.1 if i == 0 else rnd.uniform(-0.05, 0.05))
            mening = self.generera(start=frö, max_ord=max_ord_per_mening,
                                   temperatur=max(0.5, temp), slumla=rnd,
                                   topp_k=topp_k, upprepning=6)
            if not mening:
                break
            stycke.append(mening)
            # fortsättning: ett slumpat innehållsord ur meningen (ej det
            # sista – då upprepas menings slut och texten blir tråkig)
            innehåll = [w for w in mening
                        if w[0].isalnum() and len(w) >= 3
                        and w not in self.stoppord_set]
            if len(innehåll) >= 2:
                förra = frö[0] if frö else None
                kandidater = [w for w in innehåll[:-1] if w != förra] or innehåll[:-1]
                frö = [rnd.choice(kandidater)]
            elif innehåll:
                frö = [innehåll[0]]
            else:
                frö = None
        return stycke

    # ------------------------------------------------------------------
    # Utvärdering
    # ------------------------------------------------------------------
    def perplexitet(self, meningar: list[list[str]]) -> float:
        """Perplexitet på uppsättning meningar (lägre = bättre modell)."""
        summa, n = 0.0, 0
        for mening in meningar:
            u = v = BÖRJAN
            for w in mening:
                summa -= math.log2(max(self.p3(w, u, v), 1e-12))
                u, v = v, w
                n += 1
        return 2.0 ** (summa / max(n, 1))

    # ------------------------------------------------------------------
    # Hjälp för chatten
    # ------------------------------------------------------------------
    def slump_mening(self, rnd: random.Random | None = None) -> list[str]:
        if not self.meningar:
            return []
        return (rnd or random).choice(self.meningar)

    def exempelmeningar(self, ord: str, antal: int = 2) -> list[list[str]]:
        idx = self.ord_index.get(ord, [])
        return [self.meningar[i] for i in idx[:antal]]

    def vanligaste_nasta(self, ord: str, antal: int = 8) -> list[tuple[str, int]]:
        """Vanligaste ord som följer efter `ord` i korpusen."""
        c = self.bi.get(ord)
        if not c:
            return []
        return [(w, n) for w, n in c.most_common(antal) if w[0].isalnum()]
