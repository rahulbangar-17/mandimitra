// Simple auth: scrypt password hashes, HMAC-signed tokens, users stored in users.json
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const FILE = process.env.USERS_FILE || (process.env.VERCEL ? path.join("/tmp", "mandimitra-users.json") : path.join(__dirname, "users.json"));
const SECRET = process.env.AUTH_SECRET || "dev-secret-change-me"; // set AUTH_SECRET in real use
const DAY = 864e5;

class HttpError extends Error { constructor(status, message) { super(message); this.status = status; } }

const load = () => { try { return JSON.parse(fs.readFileSync(FILE, "utf8")); } catch { return {}; } };
const save = (u) => fs.writeFileSync(FILE, JSON.stringify(u, null, 1));
const hashPw = (pw, salt) => crypto.scryptSync(pw, salt, 32).toString("hex");
const pub = (u) => ({ name: u.name, phone: u.phone, district: u.district });
const mac = (b) => crypto.createHmac("sha256", SECRET).update(b).digest("base64url");

function makeToken(user) {
  const b = Buffer.from(JSON.stringify({ phone: user.phone, exp: Date.now() + 7 * DAY })).toString("base64url");
  return `${b}.${mac(b)}`;
}

function userFromToken(token) {
  if (!token) return null;
  const [b, s] = token.split(".");
  if (!b || !s) return null;
  const good = mac(b);
  if (s.length !== good.length || !crypto.timingSafeEqual(Buffer.from(s), Buffer.from(good))) return null;
  try {
    const p = JSON.parse(Buffer.from(b, "base64url").toString());
    if (p.exp < Date.now()) return null;
    return load()[p.phone] || null;
  } catch { return null; }
}

function register({ name, phone, password, district }) {
  name = String(name || "").trim(); phone = String(phone || "").trim(); password = String(password || "");
  if (name.length < 2) throw new HttpError(400, "Enter your name");
  if (!/^\d{10}$/.test(phone)) throw new HttpError(400, "Phone number must be 10 digits");
  if (password.length < 6) throw new HttpError(400, "Password must be at least 6 characters");
  const users = load();
  if (users[phone]) throw new HttpError(409, "This phone number is already registered. Log in instead.");
  const salt = crypto.randomBytes(16).toString("hex");
  users[phone] = { name, phone, district: district || "", salt, hash: hashPw(password, salt), history: [] };
  save(users);
  return { token: makeToken(users[phone]), user: pub(users[phone]) };
}

function login({ phone, password }) {
  const u = load()[String(phone || "").trim()];
  const bad = new HttpError(401, "Wrong phone number or password");
  if (!u) throw bad;
  const a = Buffer.from(hashPw(String(password || ""), u.salt)), b = Buffer.from(u.hash);
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) throw bad;
  return { token: makeToken(u), user: pub(u) };
}

function addHistory(phone, entry) {
  const users = load();
  if (!users[phone]) return;
  users[phone].history = [entry, ...(users[phone].history || [])].slice(0, 10);
  save(users);
}

module.exports = { HttpError, register, login, userFromToken, addHistory, pub };

