// SAMPLE DATA ONLY. Replace with real Agmarknet prices (see fetchPrices.js).
// Prices are generated deterministically so the demo never depends on a live API.

const CROPS = { // [base modal price Rs/quintal, perishable?]
  tomato: [1800, true], onion: [1900, false], potato: [2200, false], chilli: [14000, false],
  maize: [2300, false], paddy: [2200, false], cotton: [7000, false], turmeric: [13500, false],
};

const LOCATIONS = { // [lat, lon]
  Medchal: [17.63, 78.48], Secunderabad: [17.44, 78.50], Hyderabad: [17.38, 78.48],
  Siddipet: [18.10, 78.85], Sangareddy: [17.62, 78.09], Vikarabad: [17.34, 77.90],
  Warangal: [17.97, 79.59], Karimnagar: [18.44, 79.13], Nizamabad: [18.67, 78.09],
  Khammam: [17.25, 80.15], Mahabubnagar: [16.74, 77.99],
};

const MANDIS = {
  "Bowenpally (Hyderabad)": [17.47, 78.47], "Gudimalkapur (Hyderabad)": [17.39, 78.42],
  Shamshabad: [17.26, 78.38], Siddipet: [18.10, 78.85], Sangareddy: [17.62, 78.09],
  Warangal: [17.97, 79.59], Karimnagar: [18.44, 79.13], Nizamabad: [18.67, 78.09],
  Khammam: [17.25, 80.15], Mahabubnagar: [16.74, 77.99], Vikarabad: [17.34, 77.90],
};

function hash(str) {
  let h = 1779033703 ^ str.length;
  for (let i = 0; i < str.length; i++) { h = Math.imul(h ^ str.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
  return h >>> 0;
}
function seeded(seed) { // mulberry32
  let a = hash(seed);
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// PRICES[crop][mandi] = daily modal prices, oldest -> newest
function buildPrices(days = 14) {
  const out = {};
  for (const [crop, [base]] of Object.entries(CROPS)) {
    out[crop] = {};
    for (const mandi of Object.keys(MANDIS)) {
      const r = seeded(`${crop}-${mandi}`);
      const between = (a, b) => a + (b - a) * r();
      let level = base * between(0.88, 1.15);
      const drift = between(-0.012, 0.015);
      const series = [];
      for (let i = 0; i < days; i++) { level *= 1 + drift + between(-0.02, 0.02); series.push(Math.round(level)); }
      out[crop][mandi] = series;
    }
  }
  return out;
}

module.exports = { CROPS, LOCATIONS, MANDIS, PRICES: buildPrices() };
