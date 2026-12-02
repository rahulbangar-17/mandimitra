# MandiMitra

## Structure (two independent apps)
```
backend/   Node.js API on port 8000 (server.js, auth.js, logic.js, data.js, tests)
frontend/  Web app on port 3000 (login.html, login.js, index.html, app.js, style.css, config.js, serve.js)
```
They run in separate terminals. The frontend calls the backend at the URL in `frontend/config.js`.

## Run it (Node 18+, npm comes with Node)
Terminal 1, backend:
```
cd backend
npm install
npm start
```
Terminal 2, frontend:
```
cd frontend
npm install
npm start
```
Open http://127.0.0.1:3000 in Chrome, create an account, then log in.
`npm install` only needs running once (there are no extra packages, so it finishes instantly).
Auto-restart on code changes: `npm run dev`. Backend tests: `npm test` inside `backend`.

## Accounts
Farmers register with name, 10-digit phone, password and district, then log in. Passwords are hashed (scrypt), sessions use signed tokens (7 days), users are stored in `backend/users.json` (git-ignored). Each user's last 10 searches are saved. Set `AUTH_SECRET` before any real deployment.

## How it works
net = price x quantity - (road km x Rs/quintal/km x quantity) - market fee
- Road km = straight-line distance x 1.3 (assumption; swap for a routing API later)
- Trend = last 3 days vs 14-day average (+-3% threshold). Perishable crops get "sell soon" instead of "wait"
- Farmer can edit transport rate and fee in the UI
- UI in English / Telugu / Hindi, voice crop input via browser Web Speech API

## Decisions and rejected options
- Net profit, not raw price: raw price is what makes the nearest mandi look worse than it is
- No marketplace/trader matching: can't be validated in 9 days
- Cached snapshot: demo must not depend on a government API being up

## Honest limitations
- Prices in this prototype are a SAMPLE SNAPSHOT (backend/data.js), labelled as such in the UI. Real Agmarknet prices are the first next step (backend/fetchPrices.js is the starting point)
- Ignores crop grade, mandi fees that differ per market, loading/unloading, waiting time, and price change while travelling
- Trend rule is a simple heuristic, not a forecast

## TODO before 9 Dec
- [ ] Talk to 2-3 farmers/FPO and record what they said here
- [ ] Calibrate transport rate against real tempo/truck quotes
- [ ] Rehearse demo: tomato, 20 q, Medchal


## Field research (fill in after calls)
- Who we spoke to:
- Where they sell and why:
- Costs they forget:
- Would they trust an app / which language:
- What we changed because of it:

## Team
- Code and app: <your name>
- Farmer research, README, pitch: <teammate name>

## Login
Email + password accounts. Passwords are hashed with scrypt, sessions use HMAC-signed tokens (7 days), users are stored in backend/users.json (git-ignored). Set AUTH_SECRET before any real deployment. Limits: no password reset, no email verification, no rate limiting.
