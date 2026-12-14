# Svea – en helt egen, oberoende AI på svenska

**Svea** är en AI tränad helt från grunden på svenska texter och
**alla** svenska ordlistor. Allt körs lokalt i ren Python – **inga
externa API:er, inga AI-tjänster, inga bibliotek** (till och med det
neurala nätverket är skrivet för hand utan numpy).

```bash
python3 svea.py träna              # tränar på data/*.txt + ordlistor/*
python3 svea.py chatta             # chatta helt normalt på svenska
python3 svea.py generera --stycke 4 --amne skogen   # helt stycke text
python3 svea.py generera           # fristående meningar
python3 svea.py undersök kärlek    # fråga ordboken (1,1 miljord ord)
python3 server.py                  # 3D-visualisering + webbchatt (port 8080)
```

## Vad innehåller det?

| Del | Beskrivning |
|---|---|
| `svea/tokeniserare.py` | svensk tokenisering (å ä ö, citattecken, tankstreck, ellips) |
| `svea/korpus.py` | inläsning + städning av böckerna i `data/` |
| `svea/ordbok.py` | laddar **alla** ordlistor i `ordlistor/` och slår ihop dem |
| `svea/ngram.py` | trigram-språkmodell med interpolerad absolut utjämning, top-k-sampling, upprepningsstraff, styckesgenerering |
| `svea/neural.py` | litet neuralt nätverk (MLP) tränat med bakåtspridning – för hand |
| `svea/chatt.py` | chattrmotorn: mönster, empati, ordbok, historier och dikter |
| `svea/lagring.py` | spara/ladda tränade modeller |
| `svea.py` | kommandoradsverktyget (träna, generera, chatta, undersök) |
| `server.py` | webbserver: 3D-visualisering + chatt-API (ren Python) |
| `webb/` | 3D-vyn (three.js): neural nätverks-animation, statistik, live-chatt |

## Träningsdata

### Svenska texter (`data/`, 13 böcker, ~430 000 token)

Public domain från Project Gutenberg (via GitHub-mirret `GITenberg`):
Zacharias Topelius, Albert Engström (×2), Helena Nyblom, Olof Högberg,
Erik Sparre, Wendela Randelin, Maria Rieck-Müller, Sigge Strömberg,
Johann Wilhelm Hey, *Kardinalens frieri*, *Mosaiker* samt
*Samling af swenska ordspråk*.

### Svenska ordlistor (`ordlistor/`, **1 116 615 unika ord**)

| Fil | Innehåll | Källa |
|---|---|---|
| `sv_full.txt` | 904 474 ord med frekvenser | hermitdave/FrequencyWords |
| `swedish-words.txt` | 255 644 ord | nilsj2/swedish-words |
| `swedish-dictionary.dic` | 160 536 ord (hunspell) | LordGurr/SwedishDictionary |
| `sv_50k.txt` | 50 000 ord med frekvenser | hermitdave/FrequencyWords |
| `talbanken-frekvens.txt` | 2 616 ord med ordklasser | UD_Swedish-Talbanken |
| `stopwords-sv.txt` | 418 stoppord | stopwords-iso/stopwords-sv |

Listorna slås ihop med det högsta frekensvärdet per ord (inga
dubbelräkningar). Ordlistan tränar in i språkmodellen som prior för
okända ord – 26 777 av korpusens ord har ordlistestöd.

## Hur lär Svea sig?

1. **Språkmodellen (n-gram)** räknar alla trigrammer i korpusen och
   beräknar sannolikheter med *interpolerad absolut utjämning*:

   ```
   P3(w|u,v) = max(c3−D,0)/c2 + λ2·P2(w|v)
   P2(w|v)   = max(c2−D,0)/c1 + λ1·P1(w)
   P1(w)     = (c1(w) + α·P_ordlista(w)) / (N + α)
   ```

   Utvärderas med perplexitet på en hållen-ut data (10 % av böckerna).
   Genereringen använder top-k-sampling (k=40), upprepningsstraff,
   kontexttröskel och hälplixfilter – men sannolikhetsmodellen orörd.

2. **Det neurala nätverket** är en multi-lagers perceptron med
   inbäddningar: *två föregående ord → dold lager (tanh) → softmax på
   topp 500 ord*. Tränas med stokastisk gradientnedstigning,
   rörelsemomentum och korsentropi – allt beräknat för hand i ren
   Python (~2 ms per exempel).

3. **Chattrmotorn** svarar normalt på svenska: hälsningar, empati
   ("jag är trött"), ordboksfrågor, historier och dikter genererade
   på stället, samt frågor som seedas med användarens egna ord.

## Resultat efter träning (~6 minuter)

| Mått | Värde |
|---|---|
| Träningsdata | 431 120 token · 25 141 meningar · 13 böcker |
| Vokabulär | 36 989 unika ord · 186 879 bigrammar · 316 427 trigrammer |
| Perplexitet (utvärdering) | 1 359 (okända ord: 5,9 %) |
| Neural förlust | **6,22 → 4,91 nats** (slumpnivån är 6,22) |
| Neural träffsäkerhet | 0,2 % → **8,5 %** (42× slumpen) |
| Ordbok | 1 116 615 ord (200 000 sparas i modellen) |

## 3D-visualiseringen (`python3 server.py`)

Öppna `http://localhost:8080` (eller förhandsvisningen) för att se:

- **Det neurala nätverket i 3D** – indata → dolt lager → utdata med
  lysande signaler som rör sig längs kanterna (chattar du spelas
  extra pulser av genom nätverket)
- **Statistik-satelliter** i kretslopp med verkliga siffror från
  träningsloggen (token, ordlista, perplexitet, neural förlust)
- **Förlustkurvan** i 3D: epok 1 → 3
- **Utvecklingspanel** med ärliga mått: träffsäkerhet vs slump,
  förlustminskning, ordlistetäckning, kända ord
- **Live-chatt** till höger – skriv normalt på svenska

API:t går att använda fristående:

```bash
curl localhost:8080/api/status
curl -X POST localhost:8080/api/chatta -H 'Content-Type: application/json' \
     -d '{"text":"hej hur mår du?"}'
```

## Användning

```bash
python3 svea.py träna                     # ~6 min → modeller/svea.pkl
python3 svea.py träna --utan-nn           # bara språkmodellen (~5 s)
python3 svea.py träna --nn-epoker 5       # mer neural träning
python3 svea.py generera --stycke 5 --amne kärleken --temperatur 0.8
python3 svea.py chatta --temperatur 0.8
python3 svea.py undersök skogen
python3 server.py                         # 3D + webbchatt
```

Lägg till egna texter i `data/` och egna ordlistor i `ordlistor/`
(format: `ord frekvens`, ett ord per rad, eller hunspell `.dic`) och
kör `träna` igen – Svea lär sig av dem.

## Etikett

- Träningsdata: public domain (Project Gutenberg) + öppna ordlistor.
- Koden: helt egen, ren standardbibliotek-Python – Svea pratar bara
  svenska den har lärt sig ur texterna ovan.
