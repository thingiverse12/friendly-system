#!/usr/bin/env python3
"""Svea webbserver – 3D-visualisering + chatt-API i en fil (ren Python).

Starta:  python3 server.py          (lyssnar på 0.0.0.0:8080)
    eller PORT=3000 python3 server.py

Serverar:
  /            3D-visualiseringen (webb/)
  /api/status  träningsstatistik som JSON (riktiga siffror från modellen)
  /api/chatta  chatta med Svea: POST {"text": "..."} -> {"svar": "..."}
"""

import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svea.chatt import Chattrmotor
from svea.lagring import ladda
from svea.ordbok import Ordbok

HAR = os.path.dirname(os.path.abspath(__file__))
WEBB = os.path.join(HAR, "webb")
MODELL = os.path.join(HAR, "modeller", "svea.pkl")
PORT = int(os.environ.get("PORT", "8080"))

print("Laddar tränad modell …")
_bunt = ladda(MODELL)
_ngram = _bunt["ngram"]
_nn = _bunt.get("nn")
_stats = _bunt.get("stats", {})

_ordbok = Ordbok()
_ordbok.ordlista = _bunt.get("ordbok_ordlista", {})
_ordbok.stoppord = _bunt.get("ordbok_stoppord", set())
_ordbok.ordlista_summa = sum(_ordbok.ordlista.values()) or 1
_ordbok.ordlista_rang = {
    w: i for i, (w, _) in enumerate(
        sorted(_ordbok.ordlista.items(), key=lambda kv: -kv[1]), start=1)}
_ordbok.korpus_frekvens = {w: c for w, c in _ngram.uni.items() if w.isalnum()}

_motor = Chattrmotor(_ngram, _nn, _ordbok, temperatur=0.9, slump=11)
_las = threading.Lock()

_ns = _ngram.stats
STATUS = {
    "version": "1.0",
    "stats": {
        "token": _stats.get("token"),
        "meningar": _stats.get("meningar"),
        "böcker_antal": len(_stats.get("böcker", [])),
        "böcker": _stats.get("böcker", []),
        "ordlista_totalt": _stats.get("ordlista_ord_totalt"),
        "ordlista_sparade": _stats.get("ordlista_sparade"),
        "ordlista_per_fil": _stats.get("ordlista_per_fil", []),
        "unika_ord": _ns.get("unika_ord"),
        "bigrammar": _ns.get("unika_bigram"),
        "trigrammer": _ns.get("unika_trigram"),
        "fyra_gram": _ns.get("unika_4gram"),
        "modellordning": _ns.get("n"),
        "ordlista_i_korpus": _ns.get("ordlista_ord_i_vokabulär"),
        "ppl_träningsdel": _stats.get("ppl_träningsdel"),
        "ppl_utvärdering": _stats.get("ppl_utvärdering"),
        "oov_procent": _stats.get("oov_procent"),
        "nn_traff": _stats.get("nn_traff"),
        "nn_forlust_start": _stats.get("nn_forlust_start"),
        "nn_forlust_slut": _stats.get("nn_forlust_slut"),
        "nn_forlust_historik": (_nn.forlust_historik if _nn else []),
        "nn_vocab": (_nn.V if _nn else 0),
        "nn_dolda": (_nn.dold if _nn else 0),
        "nn_dim": (_nn.dim if _nn else 0),
        "nn_epoker": (_nn.epoker if _nn else 0),
    },
    "kommandon": ["chatta", "generera", "undersök", "träna"],
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEBB, **kwargs)

    def log_message(self, format, *args):  # tyst serverlogg
        pass

    def _json(self, data, kod=200):
        kropp = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(kropp)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(kropp)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/status":
            self._json(STATUS)
        elif self.path.startswith("/api/"):
            self._json({"fel": "okänt API-uppslag"}, 404)
        else:
            super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/chatta":
            self._json({"fel": "okänt API-uppslag"}, 404)
            return
        try:
            langd = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(langd) or b"{}")
            text = str(data.get("text", ""))[:500].strip()
            if not text:
                self._json({"svar": "Säg något så svarar jag!"})
                return
            with _las:
                svar = _motor.svar(text)
            self._json({"svar": svar})
        except Exception as e:  # aldrig krascha chatten
            self._json({"svar": f"Ursäkta, något gick fel: {e}"}, 500)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Svea 3D + chatt körs på http://0.0.0.0:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStänger ner.")
        server.server_close()


if __name__ == "__main__":
    main()
