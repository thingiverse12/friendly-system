"""n-gram-språkmodell (upp till fyra-gram) tränad på svenska texter.

Metod: interpolerad absolut utjämning (absolute discounting) med
backoff mellan nivåerna:

    P4(x|u,v,w) = max(c4−D,0)/c3 + λ3·P3(x|v,w)
    P3(x|v,w)   = max(c3−D,0)/c2 + λ2·P2(x|w)
    P2(x|w)     = max(c2−D,0)/c1 + λ1·P1(x)
    P1(x)       = (c1(x) + α·P_ordlista(x)) / (N + α)

P_ordlista hämtas från de svenska ordlistorna (1,1 miljoner ord) –
modellen tränas alltså BÅDE på svenska texter OCH på ordlistorna.

Genereringen väljer med *bästa-av-K*: flera kandidatmenningar tas fram
och den mest sannolika (längdnormaliserad) väljs – det gör att orden
kopplar ihop sig bättre.
"""

import math
import random
from collections import Counter

BÖRJAN = "<början>"


class NgramModell:
    def __init__(self, n: int = 4, utjamning: float = 0.75,
                 ordlista_alph: float = 5000.0):
        if n < 2 or n > 4:
            raise ValueError("n måste vara 2, 3 eller 4")
        self.n = n
        self.D = utjamning
        self.alpha = ordlista_alph
        self.uni: Counter = Counter()
        # niva[l] = {kontext av längd l: Counter(nästa ord)}, l = 1..n-1
        self.niva: dict[int, dict[tuple, Counter]] = {l: {} for l in range(1, n)}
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

        # Satsström: (n-1) <början> före varje mening
        ström: list[str] = []
        for mening in meningar:
            ström.extend([BÖRJAN] * (self.n - 1))
            ström.extend(mening)

        history: list[str] = []
        for w in ström:
            self.uni[w] += 1
            for L in range(1, self.n):
                if len(history) >= L:
                    ctx = tuple(history[-L:])
                else:
                    ctx = tuple([BÖRJAN] * (L - len(history))) + tuple(history)
                self.niva[L].setdefault(ctx, Counter())[w] += 1
            history.append(w)
            if len(history) >= self.n:
                history = history[-(self.n - 1):]
        self.antal_token = sum(self.uni.values())

        self.vocab = sorted(self.uni)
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
            "n": self.n,
            "unika_ord": len(self.uni),
            "unika_bigram": sum(len(c) for c in self.niva[1].values()),
            "unika_trigram": (sum(len(c) for c in self.niva[2].values())
                              if self.n > 2 else 0),
            "unika_4gram": (sum(len(c) for c in self.niva[3].values())
                            if self.n > 3 else 0),
            "unika_kontexter_bi": len(self.niva[1]),
            "unika_kontexter_tri": (len(self.niva[2]) if self.n > 2 else 0),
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
    def p(self, w: str, ctx: tuple) -> float:
        """P(w | ctx) – ctx är en tuple med de senaste orden (äldst först)."""
        if not ctx:
            c = self.uni.get(w, 0)
            return (c + self.alpha * self.plist.get(w, 0.0)) / \
                (self.antal_token + self.alpha)
        L = len(ctx)
        # antalet gånger kontexten förekommit
        if L == 1:
            c_ctx = self.uni.get(ctx[0], 0)
        else:
            föreg = self.niva[L - 1].get(ctx[:-1])
            c_ctx = föreg.get(ctx[-1], 0) if föreg else 0
        if c_ctx == 0:
            return self.p(w, ctx[1:])
        succ = self.niva[L].get(ctx)
        if succ is None:
            return self.p(w, ctx[1:])
        c = succ.get(w, 0)
        lam = self.D * len(succ) / c_ctx
        return max(c - self.D, 0.0) / c_ctx + lam * self.p(w, ctx[1:])

    def _antal_ctx(self, ctx: tuple) -> int:
        """Hur många gånger kontexten förekommit."""
        if not ctx:
            return self.antal_token
        L = len(ctx)
        if L == 1:
            return self.uni.get(ctx[0], 0)
        föreg = self.niva[L - 1].get(ctx[:-1])
        return föreg.get(ctx[-1], 0) if föreg else 0

    # ------------------------------------------------------------------
    # Generering
    # ------------------------------------------------------------------
    def kandidater(self, ctx: tuple, topp_unigram: int = 300,
                   min_frekens: int = 3) -> list[str]:
        """Kandidatmängd för nästa ord: alla kontextsuffix + vanliga ord.

        `min_frekens`: ord som förekommer färre gånger än så i korpusen
        utesluts (hälplxord släpps inte in i genererad text) – skiljetecken
        alltid tillåtna.
        """
        mängd: set[str] = set()
        for L in range(len(ctx), 0, -1):
            succ = self.niva[L].get(ctx[-L:])
            if succ:
                mängd.update(succ)
        if topp_unigram:
            mängd.update(w for w, _ in self.uni.most_common(topp_unigram))
        mängd.discard(BÖRJAN)
        if min_frekens > 1:
            mängd = {w for w in mängd
                     if w in self.TECKEN or self.uni.get(w, 0) >= min_frekens}
        return list(mängd)

    TECKEN = {".", "!", "?", ",", ";", ":", "–", "—"}

    def _generera_en(self, start: list[str] | None, max_ord: int,
                     temperatur: float, rnd: random.Random,
                     topp_k: int, upprepning: int,
                     stoppa_vid_punkt: bool) -> tuple[list[str], float]:
        """En genereringskandidat. Returnerar (token, loggsannolikhet)."""
        ctx: list[str] = [BÖRJAN] * (self.n - 1)
        ut: list[str] = []
        logp = 0.0
        antal = 0
        if start:
            for w in start[: self.n - 1]:
                if w in self.uni:
                    ctx.append(w)
                    ut.append(w)
        # trimma till n-1 (överskott från start kan inte ske, men säkerhet)
        ctx = ctx[-(self.n - 1):] if self.n > 1 else ctx

        while antal < max_ord:
            ctx_t = tuple(ctx)
            kand = self.kandidater(ctx_t)
            if not kand:
                break

            # unika kontexter (färre än 2 förekomster) litar vi inte på
            if self._antal_ctx(ctx_t) < 2 and len(ctx_t) > 1:
                rå = [max(self.p(w, ctx_t[1:]), 1e-12) for w in kand]
            else:
                rå = [max(self.p(w, ctx_t), 1e-12) for w in kand]

            # skiljeteckensregler: aldrig "…!," eller ".." eller ",."
            if ut:
                före = ut[-1]
                tillåtna = None
                if före in (".", "!", "?"):
                    tillåtna = lambda w: w[0].isalnum()      # bara ord efter meningslut
                elif före in (",", ";", ":"):
                    tillåtna = lambda w: w[0].isalnum() or w in ("–", "—")
                if tillåtna:
                    par = [(w, r) for w, r in zip(kand, rå) if tillåtna(w)]
                    if par:
                        kand, rå = [p[0] for p in par], [p[1] for p in par]

            vikter = list(rå)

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
                rå = [rå[i] for i in rang]

            total = sum(vikter)
            r = rnd.random() * total
            akk = 0.0
            val_i = len(kand) - 1
            for i, p_ in enumerate(vikter):
                akk += p_
                if r <= akk:
                    val_i = i
                    break
            val = kand[val_i]
            if val == BÖRJAN:
                break
            if not ut and not val[0].isalnum():
                # börja aldrig en mening med skiljetecken
                idx = next((i for i, w in enumerate(kand) if w[0].isalnum()), None)
                if idx is None:
                    break
                val_i = idx
                val = kand[val_i]
            ut.append(val)
            logp += math.log(max(rå[val_i], 1e-12))
            antal += 1
            ctx.append(val)
            if len(ctx) > self.n - 1:
                ctx = ctx[-(self.n - 1):]
            if stoppa_vid_punkt and val in (".", "!", "?"):
                if len(ut) >= 8 and rnd.random() < 0.75:
                    break
        return ut, logp

    def generera(self, start: list[str] | None = None, max_ord: int = 60,
                 temperatur: float = 1.0, slumla: random.Random | None = None,
                 stoppa_vid_punkt: bool = True, topp_k: int = 40,
                 upprepning: int = 6, bästa_av: int = 4) -> list[str]:
        """Generera svensk text.

        `bästa_av`: ta fram så många kandidater och välj den med högst
        längdnormaliserad sannolikhet – det gör att orden kopplar ihop
        sig märkbart bättre.
        """
        rnd = slumla or random
        if bästa_av <= 1:
            return self._generera_en(start, max_ord, temperatur, rnd,
                                     topp_k, upprepning, stoppa_vid_punkt)[0]
        bästa: tuple[list[str], float] | None = None
        bästa_betyg = -math.inf
        for _ in range(bästa_av):
            tokens, logp = self._generera_en(start, max_ord, temperatur, rnd,
                                             topp_k, upprepning, stoppa_vid_punkt)
            if not tokens:
                continue
            # längdnormaliserat betyg: medel-loggsannolikhet + liten
            # bonus så att meningsfulla meningar vinner över stubbar
            betyg = logp / len(tokens) + 0.015 * min(len(tokens), 30)
            if betyg > bästa_betyg:
                bästa_betyg = betyg
                bästa = (tokens, logp)
        return bästa[0] if bästa else []

    def generera_stycke(self, antal_meningar: int = 4, start: list[str] | None = None,
                        amne: str | None = None, temperatur: float = 0.85,
                        slumla: random.Random | None = None,
                        max_ord_per_mening: int = 40,
                        topp_k: int = 40) -> list[list[str]]:
        """Generera ett helt stycke: flera sammanhängande meningar.

        Varje mening får ett slumpat innehållsord ur föregående mening
        som start, så att texten får sammanhang utan upprepningar.
        `amne` sätter inledningen.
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
                                   topp_k=topp_k, upprepning=6, bästa_av=3)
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
                kand = [w for w in innehåll[:-1] if w != förra] or innehåll[:-1]
                frö = [rnd.choice(kand)]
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
        bredd = self.n - 1
        for mening in meningar:
            ctx = [BÖRJAN] * bredd
            for w in mening:
                summa -= math.log2(max(self.p(w, tuple(ctx)), 1e-12))
                ctx.append(w)
                if len(ctx) > bredd:
                    ctx = ctx[-bredd:]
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
        c = self.niva[1].get((ord,))
        if not c:
            return []
        return [(w, n) for w, n in c.most_common(antal) if w[0].isalnum()]
