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

## Egna inspelningar & konto

- **🎬 Importera film/ljud** i menyn – välj t.ex. en **skärminspelning**
  (mp4/webm) eller valfri ljudfil. Webbläsaren plockar ut ljudspåret
  automatiskt (`decodeAudioData`), hittar takten med energi-/flux-detektion
  och bygger en spelbar nivå: anslagen blir fallande tutor, banorna
  fördelas efter ljudets ljusstyrka och BPM uppskattas av intervallen.
  Filen spelas som bakgrundsmusik under spelet i exakt takt med noterna.
- **👤 Logga in** (Supabase-auth med e-post + lösenord, konto skapas direkt
  utan bekräftelsemail). Inloggade användare kan **Spara i mitt bibliotek** –
  ljudfilen hamnar i en privat bucket och nivån i tabellen `egna_latar`
  (RLS: du ser bara dina egna). Biblioteket hämtas vid inloggning och följer
  med mellan enheter. Utloggade gäster kan fortfarande importera och spela
  (sparas då bara i sessionen).
- Tempoval påverkar även egna låtar: ljudet spelas i rätt hastighet.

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

- **`webb/index.html`** – meny, HUD, tutorial, resultat, konto- och importmodaler
- **`webb/stil.css`** – vinterdesign med snöflingor (canvas) och kortlayout
- **`webb/latar.js`** – låtdata (`[beat, midi]`-arrayer) + generatorn
- **`webb/ljud.js`** – syntetiserat pianoljud (Web Audio, inga ljudfiler)
- **`webb/egen.js`** – decode av film/ljud, onsets, BPM, banor → spelbar nivå
- **`webb/konto.js`** – Supabase-klient: auth, egna_latar, storage `egna-ljud`
- **`webb/spel.js`** – speletillstånd, inmatning, träfflogik, poäng, rendering
- **`server.py`** – statisk filserver (stdlib, ingen beroenden)

Test: `node --check webb/*.js` samt nod-testet som verifierar att alla låtar
är sorterade, inom banorna 0–3 och har rimlig längd.
