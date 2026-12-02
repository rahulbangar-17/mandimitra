// Backend API only (no frontend files). Run with: npm start
const http = require("http");
const { CROPS, LOCATIONS } = require("./data");
const { advise } = require("./logic");
const auth = require("./auth");

const PORT = process.env.PORT || 8000;
const HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Access-Control-Allow-Origin": "*", // lets the separate frontend (port 3000) call this API
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
};
const json = (res, code, body) => { res.writeHead(code, HEADERS); res.end(JSON.stringify(body)); };

function readBody(req) {
  return new Promise((resolve, reject) => {
    let raw = "";
    req.on("data", (c) => { raw += c; if (raw.length > 1e5) req.destroy(); });
    req.on("end", () => { try { resolve(raw ? JSON.parse(raw) : {}); } catch { reject(new auth.HttpError(400, "Invalid JSON")); } });
  });
}

function requireUser(req) {
  const h = req.headers.authorization || "";
  const user = auth.userFromToken(h.startsWith("Bearer ") ? h.slice(7) : "");
  if (!user) throw new auth.HttpError(401, "Please log in");
  return user;
}

async function route(req, res, url) {
  const p = url.pathname, m = req.method;
  if (p === "/") return json(res, 200, { name: "MandiMitra API" });
  if (p === "/api/options") return json(res, 200, { crops: Object.keys(CROPS), locations: Object.keys(LOCATIONS) });
  if (p === "/api/register" && m === "POST") return json(res, 201, auth.register(await readBody(req)));
  if (p === "/api/login" && m === "POST") return json(res, 200, auth.login(await readBody(req)));
  if (p === "/api/me") return json(res, 200, auth.pub(requireUser(req)));
  if (p === "/api/history") return json(res, 200, requireUser(req).history || []);

  if (p === "/api/advice") {
    const user = requireUser(req);
    const q = url.searchParams;
    const crop = q.get("crop"), location = q.get("location");
    const qty = parseFloat(q.get("qty"));
    const rate = q.has("rate") ? parseFloat(q.get("rate")) : 0.8;
    const fee = q.has("fee") ? parseFloat(q.get("fee")) : 1.0;
    if (!(crop in CROPS) || !(location in LOCATIONS) || !(qty > 0) || !(rate >= 0) || !(fee >= 0)) {
      throw new auth.HttpError(400, "Invalid crop, location, quantity, rate or fee");
    }
    const result = advise(crop, qty, location, rate, fee);
    auth.addHistory(user.phone, { crop, qty, location, best: result.results[0].mandi, net: result.results[0].net, at: Date.now() });
    return json(res, 200, result);
  }
  throw new auth.HttpError(404, "Not found");
}

const server = http.createServer(async (req, res) => {
  if (req.method === "OPTIONS") { res.writeHead(204, HEADERS); return res.end(); }
  try { await route(req, res, new URL(req.url, `http://${req.headers.host}`)); }
  catch (e) { json(res, e.status || 500, { error: e.status ? e.message : "Server error" }); }
});

if (require.main === module) server.listen(PORT, () => console.log(`MandiMitra API running at http://127.0.0.1:${PORT}`));
module.exports = server;
