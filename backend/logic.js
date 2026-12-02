const { CROPS, LOCATIONS, MANDIS, PRICES } = require("./data");

const ROAD_FACTOR = 1.3; // straight-line km -> approx road km (assumption)
const rad = (d) => (d * Math.PI) / 180;

function haversineKm([la1, lo1], [la2, lo2]) {
  const h = Math.sin(rad(la2 - la1) / 2) ** 2 +
    Math.cos(rad(la1)) * Math.cos(rad(la2)) * Math.sin(rad(lo2 - lo1) / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.sqrt(h));
}

// last 3 days vs 14-day average, +-3% threshold
function trend(series, perishable) {
  const recent = series.slice(-3).reduce((a, b) => a + b, 0) / 3;
  const avg = series.reduce((a, b) => a + b, 0) / series.length;
  const change = ((recent - avg) / avg) * 100;
  const pct = Math.round(change * 10) / 10;
  if (change > 3) return ["sell_now", pct];
  if (change < -3) return [perishable ? "sell_soon" : "wait", pct];
  return ["steady", pct];
}

function advise(crop, qty, location, rate = 0.8, feePct = 1.0) {
  const [, perishable] = CROPS[crop];
  const origin = LOCATIONS[location];
  const results = Object.entries(MANDIS).map(([mandi, pos]) => {
    const series = PRICES[crop][mandi];
    const price = series[series.length - 1];
    const km = Math.round(haversineKm(origin, pos) * ROAD_FACTOR * 10) / 10;
    const gross = price * qty;
    const transport = km * rate * qty;
    const fee = (gross * feePct) / 100;
    const [signal, change_pct] = trend(series, perishable);
    return { mandi, price, km, gross: Math.round(gross), transport: Math.round(transport),
      fee: Math.round(fee), net: Math.round(gross - transport - fee), signal, change_pct, history: series };
  });
  results.sort((a, b) => b.net - a.net);
  const nearest = results.reduce((a, b) => (b.km < a.km ? b : a));
  return { crop, qty, perishable, results, gain_vs_nearest: results[0].net - nearest.net, nearest: nearest.mandi };
}

module.exports = { advise, trend, haversineKm };
