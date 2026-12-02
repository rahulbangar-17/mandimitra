// Optional: pull real daily prices from data.gov.in (Agmarknet) into prices_cache.json
// 1. Get a free API key at https://data.gov.in   2. set DATA_GOV_KEY   3. node fetchPrices.js
// Then change data.js to load prices_cache.json instead of buildPrices().
// Verify the dataset resource id on data.gov.in ("Current Daily Price of Various Commodities from Various Markets").
const fs = require("fs");
const KEY = process.env.DATA_GOV_KEY;
const RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"; // verify on data.gov.in
if (!KEY) { console.error("Set DATA_GOV_KEY first"); process.exit(1); }
const url = `https://api.data.gov.in/resource/${RESOURCE}?` +
  new URLSearchParams({ "api-key": KEY, format: "json", limit: "1000", "filters[state]": "Telangana" });
fetch(url).then((r) => r.json()).then((d) => {
  fs.writeFileSync("prices_cache.json", JSON.stringify(d.records, null, 1));
  console.log(d.records.length, "records saved");
}).catch((e) => { console.error(e); process.exit(1); });
