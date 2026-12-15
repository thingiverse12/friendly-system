// ================================================================
// Låtar för Magiska Rutor
// Format: noter = [beat, midi] (beat i kvartsteg från starten)
// bpm     = tempo            svårighet = lätt | medel | svår
// repetera = hur många gånger hela loppen spelas
// ================================================================

const SVARIHET = { LÄTT: "lätt", MEDEL: "medel", SVÅR: "svår" };

// ---------- riktiga melodier (folktoner / public domain) ----------
const RIKTIGA_LATAR = [
  {
    id: "twinkle", titel: "Twinkle Twinkle", artist: "Trad. barnvisa",
    bpm: 100, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 60], [1, 60], [2, 67], [3, 67], [4, 69], [5, 69], [6, 67],
      [8, 65], [9, 65], [10, 64], [11, 64], [12, 62], [13, 62], [14, 60],
      [16, 67], [17, 67], [18, 65], [19, 65], [20, 64], [21, 64], [22, 62],
      [24, 67], [25, 67], [26, 65], [27, 65], [28, 64], [29, 64], [30, 62],
      [32, 60], [33, 60], [34, 67], [35, 67], [36, 69], [37, 69], [38, 67],
      [40, 65], [41, 65], [42, 64], [43, 64], [44, 62], [45, 62], [46, 60],
    ],
  },
  {
    id: "frere", titel: "Frère Jacques", artist: "Trad. franska",
    bpm: 100, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 60], [1, 62], [2, 64], [3, 60], [4, 60], [5, 62], [6, 64], [7, 60],
      [8, 64], [9, 65], [10, 67], [12, 64], [13, 65], [14, 67],
      [16, 67], [17, 69], [18, 67], [19, 65], [20, 64], [21, 60],
      [22, 67], [23, 69], [24, 67], [25, 65], [26, 64], [27, 60],
      [28, 60], [29, 55], [30, 60], [31, 60], [32, 55], [33, 60],
    ],
  },
  {
    id: "ode", titel: "Ode to Joy", artist: "Ludwig van Beethoven",
    bpm: 110, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 64], [1, 64], [2, 65], [3, 67], [4, 67], [5, 65], [6, 64], [7, 62],
      [8, 60], [9, 60], [10, 62], [11, 64], [12, 64], [13.5, 62], [14, 62],
      [16, 64], [17, 64], [18, 65], [19, 67], [20, 67], [21, 65], [22, 64], [23, 62],
      [24, 60], [25, 60], [26, 62], [27, 64], [28, 62], [29.5, 60], [30, 60],
    ],
  },
  {
    id: "jingle", titel: "Jingle Bells", artist: "Trad. amerikansk",
    bpm: 120, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 64], [1, 64], [2, 64], [4, 64], [5, 64], [6, 64],
      [8, 64], [9, 67], [10, 72], [11, 74], [12, 76],
      [14, 77], [15, 77], [16, 77], [17, 77], [18, 77],
      [19, 76], [20, 76], [21, 76], [22, 76], [23, 74], [24, 74], [25, 76], [26, 74], [27, 67],
    ],
  },
  {
    id: "mary", titel: "Mary Had a Little Lamb", artist: "Trad. barnvisa",
    bpm: 100, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 64], [1, 62], [2, 60], [3, 62], [4, 64], [5, 64], [6, 64],
      [8, 62], [9, 62], [10, 62],
      [12, 64], [13, 67], [14, 67],
      [16, 64], [17, 62], [18, 60], [19, 62], [20, 64], [21, 64], [22, 64], [23, 64],
      [24, 62], [25, 62], [26, 64], [27, 62], [28, 60],
    ],
  },
  {
    id: "london", titel: "London Bridge", artist: "Trad. engelsk",
    bpm: 110, svårighet: "lätt", repetera: 2,
    noter: [
      [0, 67], [1, 69], [2, 67], [3, 65], [4, 64], [5, 65], [6, 67],
      [8, 62], [9, 64], [10, 65],
      [12, 64], [13, 65], [14, 67],
      [16, 67], [17, 69], [18, 67], [19, 65], [20, 64], [21, 65], [22, 67],
      [24, 62], [25, 64], [26, 60],
    ],
  },
  {
    id: "greensleeves", titel: "Greensleeves", artist: "Trad. engelsk",
    bpm: 96, svårighet: "medel", repetera: 2,
    noter: [
      [0, 69], [1, 72], [2, 74], [3, 76], [4, 77], [5, 76], [6, 74], [7, 71],
      [8, 67], [9, 69], [10, 71], [11, 72], [12, 69], [13, 69], [14, 69],
      [16, 72], [17, 74], [18, 77], [19, 79], [20, 77], [21, 76], [22, 74], [23, 71],
      [24, 67], [25, 69], [26, 71], [27, 67], [28, 69], [29, 69], [30, 69],
    ],
  },
  {
    id: "canon", titel: "Canon i D", artist: "Johann Pachelbel",
    bpm: 84, svårighet: "medel", repetera: 2,
    noter: [
      [0, 78], [1, 76], [2, 74], [3, 73], [4, 71], [5, 69], [6, 71], [7, 73],
      [8, 74], [9, 73], [10, 71], [11, 69], [12, 67], [13, 66], [14, 67], [15, 69],
      [16, 71], [17, 73], [18, 74], [19, 76], [20, 77], [21, 76], [22, 74], [23, 73],
      [24, 71], [25, 73], [26, 74], [27, 78], [28, 76], [29, 74], [30, 73], [31, 71],
    ],
  },
  {
    id: "bellaciao", titel: "Bella Ciao", artist: "Trad. italiensk",
    bpm: 116, svårighet: "medel", repetera: 2,
    noter: [
      [0, 69], [1, 69], [2, 69], [3, 69], [4, 71], [5, 72], [6, 71], [7, 69],
      [8, 69], [9, 69], [10, 69], [11, 69], [12, 71], [13, 72], [14, 71], [15, 69],
      [16, 72], [17, 71], [18, 69], [19, 69],
      [20, 72], [21, 71], [22, 69], [23, 69],
      [24, 72], [25, 71], [26, 69], [27, 69],
      [28, 72], [29, 71], [30, 69],
      [32, 69], [33, 69], [34, 69], [35, 71], [36, 72], [37, 71], [38, 69], [39, 69],
    ],
  },
  {
    id: "jul", titel: "We Wish You a Merry Christmas", artist: "Trad. engelsk",
    bpm: 108, svårighet: "medel", repetera: 2,
    noter: [
      [0, 65], [0.5, 65], [1, 65], [1.5, 69], [2, 67], [2.5, 65], [3, 67],
      [5, 69], [5.5, 69], [6, 69], [6.5, 72], [7, 70], [7.5, 69], [8, 70],
      [10, 72], [10.5, 72], [11, 72], [11.5, 69], [12, 67], [12.5, 65], [13, 67],
      [15, 67], [15.5, 69], [16, 72], [16.5, 70], [17, 69], [17.5, 65],
    ],
  },
  {
    id: "fur-elise", titel: "Für Elise", artist: "Ludwig van Beethoven",
    bpm: 140, svårighet: "svår", repetera: 2,
    noter: [
      [0, 76], [0.5, 75], [1, 76], [1.5, 75], [2, 76], [2.5, 71], [3, 74], [3.5, 72], [4, 69],
      [6, 60], [6.5, 64], [7, 69], [7.5, 71],
      [9, 64], [9.5, 68], [10, 71], [10.5, 72],
      [13, 76], [13.5, 75], [14, 76], [14.5, 75], [15, 76], [15.5, 71], [16, 74], [16.5, 72], [17, 69],
      [19, 60], [19.5, 64], [20, 69], [20.5, 71],
      [22, 64], [22.5, 68], [23, 71], [23.5, 72],
      [25, 72], [25.5, 71], [26, 69],
    ],
  },
  {
    id: "turkisk", titel: "Turkisk marsch", artist: "Wolfgang Amadeus Mozart",
    bpm: 132, svårighet: "svår", repetera: 2,
    noter: [
      [0, 71], [0.5, 69], [1, 68], [1.5, 69], [2, 71], [2.5, 69], [3, 68], [3.5, 69],
      [4, 71], [4.5, 69], [5, 68], [5.5, 64], [6, 66], [6.5, 68], [7, 66], [7.5, 64],
      [8, 71], [8.5, 69], [9, 68], [9.5, 69], [10, 71], [10.5, 69], [11, 68], [11.5, 69],
      [12, 71], [12.5, 69], [13, 68], [13.5, 64], [14, 66], [14.5, 68], [15, 66], [15.5, 64],
      [16, 69], [16.5, 71], [17, 73], [17.5, 71], [18, 69], [18.5, 71], [19, 73], [19.5, 76],
      [20, 74], [20.5, 73], [21, 71], [21.5, 69], [22, 69], [22.5, 71], [23, 73], [23.5, 71],
    ],
  },
  {
    id: "femte", titel: "Symfoni nr 5 (öppningen)", artist: "Ludwig van Beethoven",
    bpm: 120, svårighet: "svår", repetera: 2,
    noter: [
      [0, 67], [0.5, 67], [1, 67], [1.5, 63],
      [4, 65], [4.5, 65], [5, 65], [5.5, 62],
      [8, 67], [8.5, 67], [9, 67], [9.5, 63],
      [12, 63], [12.5, 67], [13, 70], [13.5, 75], [14, 75],
      [16, 67], [16.5, 67], [17, 67], [17.5, 63],
      [20, 65], [20.5, 65], [21, 65], [21.5, 62],
      [24, 63], [24.5, 67], [25, 70], [25.5, 75], [26, 75],
      [28, 70], [28.5, 67], [29, 63], [29.5, 60],
    ],
  },
];

// ---------- generator: fler låtar av algoritm (alltid samma per frö) ----------
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const DUR = { LÄTT: "lätt", MEDEL: "medel", SVÅR: "svår" };

function genereraLat(id, titel, artist, bpm, svårighet, frö) {
  const rnd = mulberry32(frö);
  const dur = svårighet === DUR.LÄTT ? 1 : 0.5;
  const tonartMol = rnd() < 0.4;
  const skala = tonartMol
    ? [0, 2, 3, 5, 7, 8, 10]   // naturlig moll
    : [0, 2, 4, 5, 7, 9, 11];  // dur
  const bas = 60 + Math.floor(rnd() * 3); // C4–E4
  // ackordprogression: grad i skalan (0=I, 5=VI ...)
  const progMoll = [0, 5, 2, 6];
  const progDur = [0, 3, 4, 0];
  const prog = tonartMol ? progMoll : progDur;
  const ackordHalvton = tonartMol ? [0, 3, 7] : [0, 4, 7];

  const barer = svårighet === DUR.LÄTT ? 16 : svårighet === DUR.MEDEL ? 20 : 24;
  const noter = [];
  for (let bar = 0; bar < barer; bar++) {
    const grad = prog[bar % prog.length];
    const rot = bas + skala[grad % 7] + (grad >= 7 ? 12 : 0);
    const toner = ackordHalvton.map((h) => rot + h);
    const skalaTon = (steg) => bas + skala[((steg % 7) + 7) % 7] + 12 * Math.floor(steg / 7);

    if (svårighet === DUR.LÄTT) {
      // en ton per beat: ackordston uppåt
      const mönster = [0, 1, 2, 1];
      for (let i = 0; i < 4; i++) {
        noter.push([bar * 4 + i, toner[mönster[i]] + (i === 3 && rnd() < 0.3 ? 12 : 0)]);
      }
    } else if (svårighet === DUR.MEDEL) {
      // åtta åttondelar: ackord + skaltoner
      const mönster = [0, 1, 2, 3, 2, 1, 0, 1];
      for (let i = 0; i < 8; i++) {
        let m;
        if (mönster[i] === 3) m = toner[0] + 12;
        else m = toner[mönster[i]];
        if (i === 7 && bar % 4 === 3) m = skalaTon(grad + 2); // genomgångston
        noter.push([bar * 4 + i * 0.5, m]);
      }
    } else {
      // svår: åttondelar med sextondelsvängar
      const mönster = [0, 1, 2, 3, 2, 1, 0, 1];
      for (let i = 0; i < 8; i++) {
        let m;
        if (mönster[i] === 3) m = toner[0] + 12;
        else m = toner[mönster[i]];
        noter.push([bar * 4 + i * 0.5, m]);
        if (bar % 2 === 1 && (i === 3 || i === 7)) {
          // sextondelsväng: två extra toner
          noter.push([bar * 4 + i * 0.5 + 0.25, skalaTon(grad + 4 + (i % 3))]);
        }
      }
    }
  }
  return { id, titel, artist, bpm, svårighet, repetera: 1, noter, genererad: true };
}

const ALGORITMSKA_LATAR = [
  ["aurora", "Aurora", "Svea Studio", 96, DUR.LÄTT, 11],
  ["midnattstag", "Midnattståg", "Svea Studio", 118, DUR.MEDEL, 22],
  ["frosteld", "Frosteld", "Svea Studio", 138, DUR.SVÅR, 33],
  ["polarnatt", "Polarnatt", "Svea Studio", 112, DUR.MEDEL, 44],
  ["vinterstjarna", "Vinterstjärna", "Svea Studio", 100, DUR.LÄTT, 55],
  ["gryningslat", "Gryningslåt", "Svea Studio", 120, DUR.MEDEL, 66],
  ["isdans", "Isdans", "Svea Studio", 144, DUR.SVÅR, 77],
  ["stjarnregn", "Stjärnregn", "Svea Studio", 92, DUR.LÄTT, 88],
  ["nattexpress", "Nattexpress", "Svea Studio", 134, DUR.SVÅR, 99],
  ["solsken", "Solsken över fjället", "Svea Studio", 108, DUR.MEDEL, 110],
].map(([id, t, a, b, s, f]) => genereraLat(id, t, a, b, s, f));

const LATAR = [...RIKTIGA_LATAR, ...ALGORITMSKA_LATAR];

// expandede noter (med repetition) + banankartläggning (pitch → bana)
function byggBanor(lat) {
  // egna inspelningar: "beat" = sekunder, banor förberäknade
  if (lat.egen) {
    return lat.tider.map((t, i) => ({
      beat: t,
      midi: [60, 64, 67, 72][lat.banor[i] % 4],
      bana: lat.banor[i],
    }));
  }
  const ut = [];
  const längd = lat.noter.reduce((m, n) => Math.max(m, n[0]), 0) + 4;
  for (let o = 0; o < (lat.repetera || 1); o++) {
    for (const [beat, midi] of lat.noter) ut.push([beat + o * längd, midi]);
  }
  const midis = ut.map((n) => n[1]);
  // rangbaserad kartläggning: lägsta tonen → bana 0, högsta → bana 3
  const unika = [...new Set(midis)].sort((a, b) => a - b);
  const rang = new Map(unika.map((m, i) => [m, i]));
  return ut.map(([beat, midi]) => ({
    beat, midi,
    bana: unika.length === 1 ? 0
      : Math.min(3, Math.max(0, Math.round((rang.get(midi) / (unika.length - 1)) * 3))),
  }));
}
