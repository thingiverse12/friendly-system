# 🎹 Magiska Rutor

Ett **2D-rytmspel i Magic Tiles 3-stil** – fyra banor, fallande pianotutor,
kombo, hälsor och stjärnor. Rent HTML5-canvas + Web Audio, inga externa beroenden.

## Spela

```bash
python3 server.py          # öppnar http://0.0.0.0:8080
```

(Spela kan också öppnas direkt som `webb/index.html` i webbläsaren.)

## Så spelas det

- Rutorna faller mot linjen. Träffa dem med **klick/pekskärm** eller tangenterna
  **D · F · J · K** (pilnycklar går också).
- **PERFECT** ≤ 75 ms, **BRA** ≤ 170 ms. Miss eller fel tryck nollställer kombon;
  en missad ruta kostar en ❤ (3 hälsor).
- Stjärnor på **25 %, 50 %, 75 %** av låten + en för att klara hela låten.
- Poäng, rekord och bästa stjärnor sparas per låt i webbläsaren (localStorage).
- Tempo kan ställas in i menyn: **Långsamt / Normalt / Snabbt** (0,85× / 1× / 1,15×).

## Låtar (23 stycken, alla gratis / public domain)

| Svårighet | Låtar |
|-----------|-------|
| **Lätt** (92–120 BPM) | Twinkle Twinkle, Frère Jacques, Ode to Joy, Jingle Bells, Mary Had a Little Lamb, London Bridge, Aurora, Vinterstjärna, Stjärnregn |
| **Medel** (84–120 BPM) | Greensleeves, Canon i D, Bella Ciao, We Wish You a Merry Christmas, Midnattståg, Polarnatt, Gryningslåt, Solsken över fjället |
| **Svår** (120–144 BPM) | Für Elise, Turkisk marsch, Symfoni nr 5, Frosteld, Isdans, Nattexpress |

De elva första är riktiga melodier; de sista tio genereras av en deterministisk
algoritm (samma frö = samma låt) med ackordprogression, skaltoner och – på svår
nivå – sextondelsvängar. Fallhöjden styrs av svårighetsgraden (längre
reaktionstid på lätt).

## Teknik

- **`webb/index.html`** – meny, HUD, tutorial och resultatsskärm
- **`webb/stil.css`** – vinterdesign med snöflingor (canvas) och kortlayout
- **`webb/latar.js`** – låtdata (`[beat, midi]`-arrayer) + generatorn
- **`webb/ljud.js`** – syntetiserat pianoljud (Web Audio, inga ljudfiler)
- **`webb/spel.js`** – speletillstånd, inmatning, träfflogik, poäng, rendering
- **`server.py`** – statisk filserver (stdlib, ingen beroenden)

Test: `node --check webb/*.js` samt nod-testet som verifierar att alla låtar
är sorterade, inom banorna 0–3 och har rimlig längd.
