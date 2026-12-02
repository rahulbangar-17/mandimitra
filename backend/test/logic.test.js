const test = require("node:test");
const assert = require("node:assert");
const { advise, trend, haversineKm } = require("../logic");

test("distance: zero and sanity", () => {
  assert.strictEqual(haversineKm([17.4, 78.5], [17.4, 78.5]), 0);
  const d = haversineKm([17.38, 78.48], [28.61, 77.21]); // Hyderabad to Delhi
  assert.ok(d > 1000 && d < 1700);
});

test("results sorted by net, descending", () => {
  const nets = advise("tomato", 20, "Medchal").results.map((r) => r.net);
  assert.deepStrictEqual(nets, [...nets].sort((a, b) => b - a));
});

test("net = gross - transport - fee", () => {
  for (const r of advise("onion", 10, "Hyderabad", 1.0, 2.0).results)
    assert.ok(Math.abs(r.net - (r.gross - r.transport - r.fee)) <= 1);
});

test("higher transport rate lowers every net", () => {
  const a = Object.fromEntries(advise("maize", 20, "Medchal", 0.5).results.map((r) => [r.mandi, r.net]));
  const b = Object.fromEntries(advise("maize", 20, "Medchal", 2.0).results.map((r) => [r.mandi, r.net]));
  for (const k in a) assert.ok(b[k] < a[k]);
});

test("trend signals", () => {
  const mk = (a, b) => [...Array(11).fill(a), ...Array(3).fill(b)];
  assert.strictEqual(trend(mk(100, 120), false)[0], "sell_now");
  assert.strictEqual(trend(mk(100, 80), false)[0], "wait");
  assert.strictEqual(trend(mk(100, 80), true)[0], "sell_soon");
  assert.strictEqual(trend(Array(14).fill(100), false)[0], "steady");
});
