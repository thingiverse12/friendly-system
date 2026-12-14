"""Litet neuralt nätverk från grunden – helt i ren Python.

Uppgiften: gissa nästa ord utifrån de två föregående orden.

Arkitektur (MLP med inbäddningar):
    indata  = inbäddning(w[t-2]) + inbäddning(w[t-1])      (dim värden)
    dold    = tanh(W1·x + b1)                                (H värden)
    utdata  = softmax(W2·h + b2)                             (V värden)

Träning: stokastisk gradientnedstigning med rörelsemomentum och
korsentropiförlust – allt beräknat för hand, utan numpy eller andra
bibliotek.
"""

import math
import random
from operator import mul

BÖRJAN = "<början>"
OKÄND = "<okänd>"


class OrdNatverk:
    def __init__(self, vokabular: list[str], dim: int = 12, dold: int = 24,
                 slump: int = 42):
        """vokabular: ordlistan över nästa-ord som nätverket kan gissa
        (index 0 = <början>, index 1 = <okänd>, resten ord från korpusen)."""
        self.vocab = list(vokabular)
        if BÖRJAN not in self.vocab:
            self.vocab = [BÖRJAN, OKÄND] + self.vocab
        self.idx = {w: i for i, w in enumerate(self.vocab)}
        self.dim = dim
        self.dold = dold
        self.V = len(self.vocab)
        rnd = random.Random(slump)

        def slump_mat(r: int, c: int) -> list[list[float]]:
            gräns = math.sqrt(6.0 / (r + c))
            return [[rnd.uniform(-gräns, gräns) for _ in range(c)] for _ in range(r)]

        # Parametrar
        self.E = slump_mat(self.V, dim)          # inbäddningar
        self.W1 = slump_mat(dold, dim)           # dold lager
        self.b1 = [0.0] * dold
        self.W2 = slump_mat(self.V, dold)        # utlager
        self.b2 = [0.0] * self.V

        # Rörelsemomentum
        self.vE = [[0.0] * dim for _ in range(self.V)]
        self.vW1 = [[0.0] * dim for _ in range(dold)]
        self.vb1 = [0.0] * dold
        self.vW2 = [[0.0] * dold for _ in range(self.V)]
        self.vb2 = [0.0] * self.V

        self.epoker = 0
        self.forlust_historik: list[float] = []

    # ------------------------------------------------------------------
    def __fram(self, i1: int, i2: int):
        """Framåtkörning. Returnerar (dolda aktiveringar, logits)."""
        E, W1, b1, W2, b2 = self.E, self.W1, self.b1, self.W2, self.b2
        e1, e2 = E[i1], E[i2]
        x = [a + b for a, b in zip(e1, e2)]
        h = [math.tanh(b1[j] + sum(map(mul, W1[j], x))) for j in range(self.dold)]
        o = [b2[i] + sum(map(mul, W2[i], h)) for i in range(self.V)]
        return h, o

    def __probs(self, o: list[float]) -> list[float]:
        m = max(o)
        exp = [math.exp(v - m) for v in o]
        s = sum(exp)
        return [v / s for v in exp]

    # ------------------------------------------------------------------
    def trana(self, sampel: list[tuple[int, int, int]],
              epoker: int = 2, lr: float = 0.08, momentum: float = 0.9,
              validering: list[tuple[int, int, int]] | None = None,
              var_5000: int = 0, logga=print) -> dict:
        """Träna på sampel = [(idx_w-2, idx_w-1, idx_mål)]."""
        rnd = random.Random(1)
        historia = {"forlust": [], "val_forlust": [], "val_traff": []}
        n = len(sampel)
        if n == 0:
            raise ValueError("inga träningsampel")
        for ep in range(epoker):
            rnd.shuffle(sampel)
            lr_ep = lr / (1.0 + 0.3 * ep)
            summa = 0.0
            for t, (i1, i2, tgt) in enumerate(sampel):
                summa += self._uppdatera(i1, i2, tgt, lr_ep, momentum)
                if var_5000 and t > 0 and t % 5000 == 0:
                    logga(f"    epok {ep+1}/{epoker}: {t}/{n} "
                          f"({100*t/n:.0f}%) snittförlust={summa/t:.3f}")
            self.epoker += 1
            medel = summa / n
            historia["forlust"].append(medel)
            rad = f"  epok {ep+1}: träningsförlust={medel:.4f}"
            if validering:
                vf, acc = self.utvardera(validering)
                historia["val_forlust"].append(vf)
                historia["val_traff"].append(acc)
                rad += f"  valideringsförlust={vf:.4f}  träffsäkerhet={acc:.1%}"
            logga(rad)
        self.forlust_historik.extend(historia["forlust"])
        return historia

    def _uppdatera(self, i1: int, i2: int, tgt: int, lr: float, momentum: float) -> float:
        E, W1, b1, W2, b2 = self.E, self.W1, self.b1, self.W2, self.b2
        vE, vW1, vb1, vW2, vb2 = self.vE, self.vW1, self.vb1, self.vW2, self.vb2
        dim, dold, V = self.dim, self.dold, self.V

        # --- framåt ---
        e1, e2 = E[i1], E[i2]
        x = [a + b for a, b in zip(e1, e2)]
        h = [math.tanh(b1[j] + sum(map(mul, W1[j], x))) for j in range(dold)]
        o = [b2[i] + sum(map(mul, W2[i], h)) for i in range(V)]
        m = max(o)
        exp = [math.exp(v - m) for v in o]
        s = sum(exp)
        p = [v / s for v in exp]
        forlust = -math.log(max(p[tgt], 1e-12))

        # --- bakåt: utlager ---
        do = list(p)
        do[tgt] -= 1.0
        dh = [0.0] * dold
        for i in range(V):
            di = do[i]
            if di == 0.0:
                continue
            row, vrow = W2[i], vW2[i]
            # beräkna dh med Vikten FÖRE uppdatering
            for k in range(dold):
                dh[k] += di * row[k]
            # uppdatera
            for k in range(dold):
                v = momentum * vrow[k] - lr * di * h[k]
                vrow[k] = v
                row[k] += v
            vb2[i] = momentum * vb2[i] - lr * di

        # --- bakåt: dold lager ---
        dz = [(1.0 - h[j] * h[j]) * dh[j] for j in range(dold)]
        for j in range(dold):
            dzj = dz[j]
            if dzj == 0.0:
                continue
            row, vrow = W1[j], vW1[j]
            for k in range(dim):
                v = momentum * vrow[k] - lr * dzj * x[k]
                vrow[k] = v
                row[k] += v
            vb1[j] = momentum * vb1[j] - lr * dzj

        # --- inbäddningar (w[t-2] och w[t-1]) ---
        for idx in (i1, i2):
            row, vrow = E[idx], vE[idx]
            for k in range(dim):
                g = 0.0
                for j in range(dold):
                    g += dz[j] * W1[j][k]
                v = momentum * vrow[k] - lr * g
                vrow[k] = v
                row[k] += v

        return forlust

    # ------------------------------------------------------------------
    def utvardera(self, sampel: list[tuple[int, int, int]]) -> tuple[float, float]:
        """Returnerar (medel korsentropi, träffsäkerhet)."""
        summa, träff = 0.0, 0
        for i1, i2, tgt in sampel:
            _, o = self.__fram(i1, i2)
            p = self.__probs(o)
            summa += -math.log(max(p[tgt], 1e-12))
            if max(range(len(p)), key=lambda i: p[i]) == tgt:
                träff += 1
        n = len(sampel)
        return summa / n, träff / n

    def gissa(self, ord1: str, ord2: str, topp: int = 5) -> list[tuple[str, float]]:
        """Gissa nästa ord givet de två föregående."""
        i1 = self.idx.get(ord1, self.idx.get(OKÄND, 1))
        i2 = self.idx.get(ord2, self.idx.get(OKÄND, 1))
        _, o = self.__fram(i1, i2)
        p = self.__probs(o)
        rang = sorted(range(len(p)), key=lambda i: -p[i])[:topp]
        return [(self.vocab[i], p[i]) for i in rang if self.vocab[i] != BÖRJAN]
