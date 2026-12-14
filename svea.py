#!/usr/bin/env python3
"""Svea – en helt egen oberoende AI på svenska.

Kommandon:
  python3 svea.py träna          Träna modellerna på svenska texter + ordlistor
  python3 svea.py generera       Generera svensk text
  python3 svea.py chatta         Chatta med Svea
  python3 svea.py undersök ORD   Fråga ordboken om ett ord
"""

import argparse
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svea.chatt import Chattrmotor
from svea.korpus import ladda_katalog, platt
from svea.lagring import ladda, spara
from svea.neural import BÖRJAN, OKÄND, OrdNatverk
from svea.ngram import NgramModell
from svea.ordbok import Ordbok
from svea.tokeniserare import dela_meningar, text_av_mening

HAR_MODELL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "modeller", "svea.pkl")


# ======================================================================
# träna
# ======================================================================
def cmd_traena(a) -> int:
    start = time.time()
    print("=" * 62)
    print("SVEA – träning av en helt egen, oberoende AI (ren Python)")
    print("=" * 62)

    # 1. Korpus ---------------------------------------------------------
    print(f"\n[1/5] Laddar svenska texter från {a.data}/ …")
    böcker = ladda_katalog(a.data)
    if not böcker:
        print(f"  FEL: inga .txt-filer i {a.data}/")
        return 1
    alla_meningar = platt([m for _, m in böcker])
    rng = random.Random(a.slump)
    rng.shuffle(alla_meningar)
    n_ut = max(1, int(len(alla_meningar) * a.ut))
    ut_meningar, trn_meningar = alla_meningar[:n_ut], alla_meningar[n_ut:]
    antal_token = sum(len(m) for m in alla_meningar)
    print(f"  {len(böcker)} böcker, {len(alla_meningar):,} meningar, "
          f"{antal_token:,} token")
    print(f"  träningsuppsättning: {len(trn_meningar):,} meningar | "
          f"utvärdering: {len(ut_meningar):,} meningar")

    # 2. Ordlistor (ALLA i katalogen) ------------------------------------
    print(f"\n[2/5] Laddar ALLA ordlistor från {a.ordlista} …")
    ordbok = Ordbok()
    ordbok.ladda(a.ordlista, a.stoppord)
    ordbok.rakna_korpus(trn_meningar)
    for fil, n in ordbok.ordlista_per_fil:
        print(f"    {fil}: {n:,} ord")
    print(f"  sammanslaget: {len(ordbok.ordlista):,} unika svenska ord")
    print(f"  stoppord: {len(ordbok.stoppord)}")
    print(f"  unika ord i korpusen: {len(ordbok.korpus_frekvens):,}")

    # 3. Språkmodell ----------------------------------------------------
    print(f"\n[3/5] Tränar {a.n_gram}-gram-språkmodellen …")
    t0 = time.time()
    ngram = NgramModell(n=a.n_gram, utjamning=a.utjamning,
                        ordlista_alph=a.ordlista_alph)
    ngram.trana(trn_meningar, ordbok.ordlista, ordbok.ordlista_summa,
                stoppord=ordbok.stoppord)
    s = ngram.stats
    rad = (f"  {s['token']:,} token | {s['unika_ord']:,} unika ord | "
           f"{s['unika_bigram']:,} bigrammer | {s['unika_trigram']:,} trigrammer")
    if s.get("unika_4gram"):
        rad += f" | {s['unika_4gram']:,} fyra-gram"
    print(rad)
    print(f"  {s['ordlista_ord_i_vokabulär']:,} ordlistanord används som prior")
    ppl_trn = ngram.perplexitet(trn_meningar[:3000])
    ppl_ut = ngram.perplexitet(ut_meningar)
    oov = sum(1 for m in ut_meningar for w in m if w not in ngram.uni)
    n_ut_tok = sum(len(m) for m in ut_meningar)
    print(f"  perplexitet träningsdel: {ppl_trn:.1f} | utvärderingsdel: {ppl_ut:.1f} "
          f"(lägre = bättre)")
    print(f"  okända ord i utvärderingsdelen: {oov}/{n_ut_tok} "
          f"({100*oov/max(n_ut_tok,1):.1f}%)")
    print(f"  klar på {time.time()-t0:.1f} s")
    print("\n  Provgenerering:")
    for _ in range(2):
        print("   •", text_av_mening(ngram.generera(max_ord=30, temperatur=0.9,
                                                    slumla=rng)))

    # 4. Neuralt nätverk ------------------------------------------------
    nn = None
    if not a.utan_nn:
        print(f"\n[4/5] Tränar neuralt nätverk (nästa ord, topp {a.nn_ord} ord) …")
        t0 = time.time()
        # vokabulär: vanligaste ord i träningskorpusen (endast ord, inte tecken)
        frek = {w: c for w, c in ngram.uni.items()
                if w.isalnum() and w != BÖRJAN}
        vok = [w for w, _ in sorted(frek.items(), key=lambda kv: -kv[1])[:a.nn_ord]]
        nn = OrdNatverk(vok, dim=a.nn_dim, dold=a.nn_dold, slump=a.slump)
        # bygg sampel: (före-före, före, mål)
        sampel = []
        for mening in trn_meningar:
            u = v = BÖRJAN
            for w in mening:
                if w in nn.idx and w.isalnum():
                    sampel.append((nn.idx.get(u, nn.idx[OKÄND]),
                                   nn.idx.get(v, nn.idx[OKÄND]),
                                   nn.idx[w]))
                u, v = v, w
        # blanda + dela upp tränings/utvärdering
        random.Random(a.slump).shuffle(sampel)
        if len(sampel) > a.nn_sampel:
            steg = len(sampel) / a.nn_sampel
            sampel = [sampel[int(i * steg)] for i in range(a.nn_sampel)]
        n_val = max(1, int(len(sampel) * 0.1))
        val, trn_s = sampel[:n_val], sampel[n_val:]
        print(f"  {len(trn_s):,} träningsampel | {len(val):,} utvärderingsampel | "
              f"vokabulär {nn.V} | {nn.dim}×{nn.dold} dolda noder")
        print(f"  jämförelse: slump = förlust {math.log(nn.V):.2f} nats, "
              f"träffsäkerhet {100/nn.V:.1f}%")
        hist = nn.trana(trn_s, epoker=a.nn_epoker, lr=a.nn_lr, momentum=0.9,
                        validering=val, var_5000=5000, logga=print)
        print(f"  klar på {time.time()-t0:.1f} s")
        print("\n  Nästa-ord-gissningar från det neurale nätverket:")
        for c1, c2 in [("och", "det"), ("kungen", "sade"), ("hon", "var")]:
            g = nn.gissa(c1, c2, topp=3)
            if g:
                print(f"   • {c1} {c2} → " +
                      ", ".join(f"{w} ({p:.0%})" for w, p in g))
        nn.forlust_historik = hist["forlust"]

    # 5. Spara ----------------------------------------------------------
    print(f"\n[5/5] Sparar modellen till {a.modell} …")
    # Ordlistan kan vara miljontals ord – spara de {a.ordlista_spard} vanligaste
    # (räcker för alla rimliga ordförklaringar och håller filen hanterlig)
    GRANS = a.ordlista_spard
    spare_ordlista = dict(
        sorted(ordbok.ordlista.items(), key=lambda kv: -kv[1])[:GRANS])
    storlek = spara(a.modell, ngram, nn, extra={
        "ordbok_ordlista": spare_ordlista,
        "ordbok_stoppord": ordbok.stoppord,
        "stats": {"ppl_träningsdel": ppl_trn, "ppl_utvärdering": ppl_ut,
                  "böcker": [b for b, _ in böcker],
                  "meningar": len(alla_meningar), "token": antal_token,
                  "ordlista_ord_totalt": len(ordbok.ordlista),
                  "ordlista_sparade": len(spare_ordlista),
                  "ordlista_per_fil": ordbok.ordlista_per_fil,
                  "nn_traff": (hist["val_traff"][-1] if nn and hist["val_traff"] else None),
                  "nn_forlust_slut": (hist["forlust"][-1] if nn and hist["forlust"] else None),
                  "nn_forlust_start": (hist["forlust"][0] if nn and hist["forlust"] else None)},
    })
    print(f"  ordlistan: {len(spare_ordlista):,} av {len(ordbok.ordlista):,} ord sparade")
    print(f"  {storlek / 1e6:.1f} MB sparad")
    print(f"\nKlart! Prova: python3 svea.py chatta  |  python3 svea.py generera")
    print(f"Total tid: {time.time()-start:.1f} s")
    return 0


# ======================================================================
# generera
# ======================================================================
def cmd_generera(a) -> int:
    bunt = ladda(a.modell)
    ngram: NgramModell = bunt["ngram"]
    rng = random.Random(a.slump)
    start = None
    if a.start:
        start = [t for t in dela_meningar(a.start)[0] if t not in (".", "!", "?")]
    print()
    if a.stycke:
        # ett sammanhängande stycke: varje mening fortsätter från föregående
        stycke = ngram.generera_stycke(antal_meningar=a.stycke, start=start,
                                       amne=a.amne, temperatur=a.temperatur,
                                       slumla=rng, max_ord_per_mening=a.ord)
        for mening in stycke:
            print(" ", text_av_mening(mening))
    else:
        for i in range(a.meninger):
            ord_ = ngram.generera(start=start if i == 0 else None,
                                  max_ord=a.ord, temperatur=a.temperatur,
                                  slumla=rng)
            print(" ", text_av_mening(ord_))
    print()
    return 0


# ======================================================================
# chatta
# ======================================================================
def cmd_chatta(a) -> int:
    bunt = ladda(a.modell)
    ngram: NgramModell = bunt["ngram"]
    nn: OrdNatverk | None = bunt.get("nn")
    ordbok = Ordbok()
    ordbok.ordlista = bunt.get("ordbok_ordlista", {})
    ordbok.stoppord = bunt.get("ordbok_stoppord", set())
    ordbok.ordlista_summa = sum(ordbok.ordlista.values()) or 1
    ordbok.ordlista_rang = {
        w: i for i, (w, _) in enumerate(
            sorted(ordbok.ordlista.items(), key=lambda kv: -kv[1]), start=1)}
    # korpusräkningarna finns i språkmodellens unigram-täljare
    ordbok.korpus_frekvens = {w: c for w, c in ngram.uni.items() if w.isalnum()}
    motor = Chattrmotor(ngram, nn, ordbok, temperatur=a.temperatur, slump=a.slump)

    print("=" * 62)
    print("SVEA – chatta på svenska (skriv 'avsluta' för att sluta)")
    print("=" * 62)
    print("Svea: Hej! Jag är Svea, en helt egen AI tränad på svenska texter")
    print("      och ordlistor. Vad vill du prata om?")
    while True:
        try:
            anv = input("Du:  ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSvea: Hejdå!")
            break
        if not anv:
            continue
        if anv.lower() in ("avsluta", "quit", "exit", "hejdå", "bye"):
            print("Svea: Hejdå och ha en trevlig dag!")
            break
        svar = motor.svar(anv)
        print(f"Svea: {svar}")
    return 0


# ======================================================================
# undersök
# ======================================================================
def cmd_undersok(a) -> int:
    bunt = ladda(a.modell)
    ngram: NgramModell = bunt["ngram"]
    ordbok = Ordbok()
    ordbok.ordlista = bunt.get("ordbok_ordlista", {})
    ordbok.stoppord = bunt.get("ordbok_stoppord", set())
    ordbok.ordlista_summa = sum(ordbok.ordlista.values()) or 1
    ordbok.ordlista_rang = {
        w: i for i, (w, _) in enumerate(
            sorted(ordbok.ordlista.items(), key=lambda kv: -kv[1]), start=1)}
    # korpusräkningarna finns i modellens unigram-täljare
    ordbok.korpus_frekvens = {w: c for w, c in ngram.uni.items() if w.isalnum()}

    fakta = ordbok.ordkunskap(a.ord)
    print("=" * 62)
    print(f"ORDKUNSKAP: {fakta['ord']}")
    print("=" * 62)
    print(f"  led (gissat)          : {fakta['led']}")
    print(f"  längd                 : {fakta['langd']} tecken")
    print(f"  stoppord              : {'ja' if fakta['stoppord'] else 'nej'}")
    if fakta["ordlista_rang"]:
        print(f"  ordlistan             : plats {fakta['ordlista_rang']} av "
              f"{len(ordbok.ordlista):,} (frekvens {fakta['ordlista_frekvens']:,})")
    else:
        print(f"  ordlistan             : finns inte med ({len(ordbok.ordlista):,} vanligaste)")
    if fakta["korpus_rang"]:
        print(f"  korpus (13 böcker)    : {fakta['korpus_frekvens']} gånger, "
              f"plats {fakta['korpus_rang']}")
    else:
        print("  korpus                : förekommer inte i träningsböckerna")

    nasta = ngram.vanligaste_nasta(fakta["ord"], antal=8)
    if nasta:
        print("  vanligast efter ordet : " +
              ", ".join(f"{w} ({n})" for w, n in nasta))
    exempel = ngram.exempelmeningar(fakta["ord"], antal=2)
    for i, m in enumerate(exempel, 1):
        print(f"  exempel {i}            : {text_av_mening(m)}")
    nn = bunt.get("nn")
    if nn and fakta["ord"] in nn.idx:
        g = nn.gissa(fakta["led"], fakta["ord"], topp=4)
        if g:
            print("  neural gissning efter : " +
                  ", ".join(f"{w} ({p:.0%})" for w, p in g))
    return 0


# ======================================================================
# argument
# ======================================================================
def bygg_arg() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="svea", description="Svea – en helt egen oberoende AI på svenska")
    sub = p.add_subparsers(dest="kommando", required=True)

    t = sub.add_parser("träna", help="träna modellerna")
    t.add_argument("--data", default="data", help="katalog med svenska texter")
    t.add_argument("--ordlista", default="ordlistor",
                   help="katalog med ALLA svenska ordlistor (eller en fil)")
    t.add_argument("--stoppord", default="ordlistor/stopwords-sv.txt")
    t.add_argument("--modell", default=HAR_MODELL)
    t.add_argument("--ut", type=float, default=0.1, help="andel utvärderingsdata")
    t.add_argument("--slump", type=int, default=42)
    t.add_argument("--ordlista-spard", type=int, default=200_000,
                   help="hur många ordlistans ord som sparas i modellen")
    t.add_argument("--utjamning", type=float, default=0.75, help="D i språkmodellen")
    t.add_argument("--n-gram", type=int, default=4, choices=(2, 3, 4),
                   help="modellordning (4 = fyra-gram, bäst ordkoppling)")
    t.add_argument("--ordlista-alph", type=float, default=5000.0,
                   help="styrkan av ordlistans prior (α)")
    t.add_argument("--nn-ord", type=int, default=500, help="vokabulär för NN")
    t.add_argument("--nn-sampel", type=int, default=60000, help="antal träningsampel")
    t.add_argument("--nn-epoker", type=int, default=3)
    t.add_argument("--nn-dim", type=int, default=12)
    t.add_argument("--nn-dold", type=int, default=24)
    t.add_argument("--nn-lr", type=float, default=0.01,
                   help="inlärningstakt (momentum 0.9 ger effektivt ~10×)")
    t.add_argument("--utan-nn", action="store_true", help="hoppa över neuralt nätverk")
    t.set_defaults(func=cmd_traena)

    g = sub.add_parser("generera", help="generera svensk text")
    g.add_argument("--modell", default=HAR_MODELL)
    g.add_argument("--ord", type=int, default=60, help="max antal ord per mening")
    g.add_argument("--meninger", type=int, default=3)
    g.add_argument("--temperatur", type=float, default=0.9)
    g.add_argument("--start", default=None, help="inledande text")
    g.add_argument("--stycke", type=int, default=0,
                   help="antal meningar i ett sammanhängande stycke")
    g.add_argument("--amne", default=None, help="ämne/inledningsord (t.ex. skogen)")
    g.add_argument("--slump", type=int, default=None)
    g.set_defaults(func=cmd_generera)

    c = sub.add_parser("chatta", help="chatta med Svea")
    c.add_argument("--modell", default=HAR_MODELL)
    c.add_argument("--temperatur", type=float, default=0.95)
    c.add_argument("--slump", type=int, default=7)
    c.set_defaults(func=cmd_chatta)

    u = sub.add_parser("undersök", help="fråga ordboken om ett ord")
    u.add_argument("ord")
    u.add_argument("--modell", default=HAR_MODELL)
    u.set_defaults(func=cmd_undersok)
    return p


def main(argv=None) -> int:
    args = bygg_arg().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
