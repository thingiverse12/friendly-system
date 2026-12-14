# Svea – en helt egen, oberoende AI på svenska

**Svea** är en AI som tränats helt från grunden på svenska texter och
svenska ordlistor. Allt körs lokalt i ren Python – **inga externa
API:er, inga AI-tjänster, inga bibliotek** (till och med det neurala
nätverket är skrivet för hand utan numpy).

```
python3 svea.py träna        # tränar på data/*.txt + ordlistor/*.txt
python3 svea.py chatta       # prata med Svea
python3 svea.py generera     # generera svensk text
python3 svea.py undersök kärlek   # fråga ordboken
```

## Vad innehåller det?

| Del | Beskrivning |
|---|---|
| `svea/tokeniserare.py` | svensk tokenisering (å ä ö, citattecken, tankstreck, ellips) |
| `svea/korpus.py` | inläsning + städning av böckerna i `data/` |
| `svea/ordbok.py` | ordlista med frekvenser, stoppord, ordkunskap och led-gissningar |
| `svea/ngram.py` | trigram-språkmodell med interpolerad absolut utjämning |
| `svea/neural.py` | litet neuralt nätverk (MLP) tränat med bakåtspridning – för hand |
| `svea/chatt.py` | chattrmotorn: mönster, ordkunskap och genererade svar |
| `svea/lagring.py` | spara/ladda tränade modeller |
| `svea.py` | kommandoradsverktyget (träna, generera, chatta, undersök) |

## Träningsdata

**Svenska texter** (`data/`, 13 böcker, ~430 000 token, public domain
från Project Gutenberg via GitHub-mirret `GITenberg`):

- Zacharias Topelius – *Sagor af Z. Topelius*
- Olof Högberg – *Fågelskytten och andra berättelser*
- Helena Nyblom – *Helena Nybloms sagor*
- Albert Engström – *Genom mina guldbågade glasögon*, *Kryss och landkänning*
- Erik Sparre – *Erik Sparres bästa*
- Wendela Randelin – *Den fallna*
- Maria Rieck-Müller – *Fjällbyfolk*
- Sigge Strömberg – *Vildhjärnor*
- Johann Wilhelm Hey – *Femtio fabler för barn*
- samt *Kardinalens frieri*, *Mosaiker* och
  *Samling af swenska ordspråk* (olika författare)

**Svenska ordlistor** (`ordlistor/`):

- `sv_50k.txt` – 50 000 svenska ord med frekvenser
  (från [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords))
- `stopwords-sv.txt` – 418 svenska stoppord
  (från [stopwords-iso/stopwords-sv](https://github.com/stopwords-iso/stopwords-sv))

## Hur lär Svea sig?

1. **Språkmodellen (n-gram)** räknar alla trigrammer i korpusen och
   beräknar sannolikheter med *interpolerad absolut utjämning*:

   ```
   P3(w|u,v) = max(c3−D,0)/c2 + λ2·P2(w|v)
   P2(w|v)   = max(c2−D,0)/c1 + λ1·P1(w)
   P1(w)     = (c1(w) + α·P_ordlista(w)) / (N + α)
   ```

   Sista leden gör att **ordlistan** tränar in: okända ord får en
   sannolikhet från de 50 000 ordens frekvenser i stället för noll.
   Utvärderas med perplexitet på en hållen-ut data (10 % av böckerna).

2. **Det neurala nätverket** är en multi-lagers perceptron med
   inbäddningar: *två föregående ord → dold lager (tanh) → softmax på
   topp 500 ord*. Tränas med stokastisk gradientnedstigning,
   rörelsemomentum och korsentropi – allt beräknat för hand i ren
   Python (~2 ms per exempel).

3. **Chattrmotorn** kombinerar allt: inbyggda svenska mönster
   (hej, vem är du, vad betyder …), ordbokens fakta och genererad text
   seedad med användarens egna innehållsord + exempelmeningar ur
   böckerna.

## Exempel

```
$ python3 svea.py undersök kärlek
==============================================================
ORDKUNSKAP: kärlek
==============================================================
  led (gissat)          : kärlek
  ordlistan             : plats 572 av 50,000 (frekvens 16,397)
  korpus (13 böcker)    : 161 gånger, plats 226
  vanligast efter ordet : och (19), till (12), är (5), i (4) ...

$ python3 svea.py generera --meninger 3
 Den arma olyckliga henne, och den ena hand ombunden.
 ...
```

## Användning

```bash
python3 svea.py träna                    # ~6 min, sparar modeller/svea.pkl
python3 svea.py träna --utan-nn          # bara språkmodellen (~5 s)
python3 svea.py träna --nn-epoker 5      # mer neural träning
python3 svea.py chatta --temperatur 0.8  # mer fokuserade svar
python3 svea.py generera --start "Det var en gång" --ord 40
python3 svea.py undersök skogen
```

Lägg till egna texter i `data/` (rena `.txt`-filer, gärna public
domain) och kör `träna` igen – Svea lär sig av dem.

## Etikett

- Träningsdata: public domain (Project Gutenberg).
- Koden: helt egen, ingen kod från stora AI-modeller används i drift –
  Svea pratar bara svenska den har lärt sig ur texterna ovan.
