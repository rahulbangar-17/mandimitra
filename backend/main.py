"""MandiMitra API: cached mandi prices and transport-adjusted recommendations."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse


ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

# Vercel's deployment filesystem is read-only. Always use /tmp there, even if an
# old MANDIMITRA_DB_PATH environment variable points into the deployed project.
# /tmp is writable but ephemeral; use a managed database for durable production data.
if os.getenv("VERCEL"):
    DB_PATH = Path("/tmp/mandimitra.sqlite3")
else:
    DB_PATH = Path(os.getenv("MANDIMITRA_DB_PATH", str(BACKEND_DIR / "mandimitra.sqlite3")))
DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "").strip()
DATA_GOV_RESOURCE_ID = os.getenv("DATA_GOV_RESOURCE_ID", "").strip()
DATA_GOV_BASE_URL = os.getenv("DATA_GOV_BASE_URL", "https://api.data.gov.in/resource").rstrip("/")
PRICE_REFRESH_SECONDS = int(os.getenv("PRICE_REFRESH_SECONDS", "3600"))
ALLOWED_CROPS = ("tomato", "paddy", "chilli", "cotton", "maize")
ALLOWED_ORIGINS = ("Hyderabad", "Medchal", "Warangal", "Nizamabad")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("mandimitra")


# Approximate road distances for the prototype. Replace with mapped road distances before launch.
MARKETS: dict[str, dict[str, Any]] = {
    "Bowenpally": {
        "district": "Hyderabad",
        "distance": {"Hyderabad": 12, "Medchal": 34, "Warangal": 145, "Nizamabad": 175},
        "prices": {"tomato": 2000, "paddy": 2320, "chilli": 9800, "cotton": 7100, "maize": 2180},
        "change": {"tomato": 4.2, "paddy": -1.1, "chilli": 3.4, "cotton": 0.8, "maize": -2.1},
    },
    "Warangal": {
        "district": "Warangal",
        "distance": {"Hyderabad": 145, "Medchal": 160, "Warangal": 8, "Nizamabad": 180},
        "prices": {"tomato": 2300, "paddy": 2380, "chilli": 10200, "cotton": 7350, "maize": 2260},
        "change": {"tomato": 7.1, "paddy": 0.6, "chilli": 5.2, "cotton": -1.4, "maize": 1.8},
    },
    "Nizamabad": {
        "district": "Nizamabad",
        "distance": {"Hyderabad": 175, "Medchal": 155, "Warangal": 180, "Nizamabad": 10},
        "prices": {"tomato": 2150, "paddy": 2290, "chilli": 9600, "cotton": 7250, "maize": 2310},
        "change": {"tomato": -2.8, "paddy": 1.3, "chilli": -3.1, "cotton": 2.4, "maize": 3.8},
    },
    "Karimnagar": {
        "district": "Karimnagar",
        "distance": {"Hyderabad": 165, "Medchal": 125, "Warangal": 70, "Nizamabad": 70},
        "prices": {"tomato": 2100, "paddy": 2350, "chilli": 10100, "cotton": 7200, "maize": 2240},
        "change": {"tomato": 1.2, "paddy": 2.2, "chilli": 2.1, "cotton": 0.5, "maize": -0.4},
    },
    "Khammam": {
        "district": "Khammam",
        "distance": {"Hyderabad": 190, "Medchal": 220, "Warangal": 120, "Nizamabad": 280},
        "prices": {"tomato": 1950, "paddy": 2410, "chilli": 10500, "cotton": 7000, "maize": 2150},
        "change": {"tomato": -4.4, "paddy": 1.8, "chilli": 6.7, "cotton": -2.6, "maize": 0.3},
    },
    "Gadwal": {
        "district": "Jogulamba Gadwal",
        "distance": {"Hyderabad": 210, "Medchal": 240, "Warangal": 240, "Nizamabad": 260},
        "prices": {"tomato": 2250, "paddy": 2200, "chilli": 9700, "cotton": 7400, "maize": 2200},
        "change": {"tomato": 2.9, "paddy": -2.1, "chilli": 0.9, "cotton": 3.1, "maize": 1.1},
    },
}

CROP_ALIASES = {
    "tomato": ("tomato", "tomatoes"),
    "paddy": ("paddy", "rice", "dhan"),
    "chilli": ("chilli", "chili", "mirchi"),
    "cotton": ("cotton", "kapas"),
    "maize": ("maize", "corn"),
}
MARKET_ALIASES = {
    "bowenpally": "Bowenpally",
    "bowenpalli": "Bowenpally",
    "warangal": "Warangal",
    "nizamabad": "Nizamabad",
    "karimnagar": "Karimnagar",
    "khammam": "Khammam",
    "gadwal": "Gadwal",
}

_refresh_lock = asyncio.Lock()
_last_refresh: dict[str, float] = {}


def connect_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def database() -> sqlite3.Connection:
    connection = connect_db()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with database() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS price_history (
                   crop TEXT NOT NULL,
                   market TEXT NOT NULL,
                   district TEXT NOT NULL,
                   price_date TEXT NOT NULL,
                   modal_price REAL NOT NULL,
                   source TEXT NOT NULL,
                   PRIMARY KEY (crop, market, price_date, source)
               )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS market_distances (
                   origin TEXT NOT NULL,
                   market TEXT NOT NULL,
                   distance_km REAL NOT NULL,
                   PRIMARY KEY (origin, market)
               )"""
        )
        for market_name, market in MARKETS.items():
            for origin, distance in market["distance"].items():
                db.execute(
                    "INSERT OR REPLACE INTO market_distances(origin, market, distance_km) VALUES (?, ?, ?)",
                    (origin, market_name, distance),
                )
    seed_demo_history()


def seed_demo_history() -> None:
    """Populate eight clearly marked demo days so the sample trend can be shown immediately."""
    today = date.today()
    with database() as db:
        for market_name, market in MARKETS.items():
            for crop in ALLOWED_CROPS:
                current_price = float(market["prices"][crop])
                change_percent = float(market["change"][crop])
                old_price = current_price / (1 + change_percent / 100)
                for days_ago in range(7, -1, -1):
                    progress = (7 - days_ago) / 7
                    sample_price = round(old_price + (current_price - old_price) * progress, 2)
                    sample_day = (today - timedelta(days=days_ago)).isoformat()
                    db.execute(
                        """INSERT INTO price_history(crop, market, district, price_date, modal_price, source)
                           VALUES (?, ?, ?, ?, ?, 'demo')
                           ON CONFLICT(crop, market, price_date, source) DO UPDATE SET
                             district = excluded.district, modal_price = excluded.modal_price""",
                        (crop, market_name, market["district"], sample_day, sample_price),
                    )


def _normalized_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _number(value: Any) -> float | None:
    try:
        cleaned = str(value).replace(",", "").strip()
        return float(cleaned) if cleaned else None
    except (TypeError, ValueError):
        return None


def _parse_date(value: Any) -> date:
    if not value:
        return date.today()
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y"):
        try:
            return datetime.strptime(raw[:11], fmt).date()
        except ValueError:
            pass
    return date.today()


def _field(record: dict[str, Any], *names: str) -> Any:
    normalized = {_normalized_key(key): value for key, value in record.items()}
    for name in names:
        if _normalized_key(name) in normalized:
            return normalized[_normalized_key(name)]
    return None


def _crop_for_record(value: Any) -> str | None:
    text = _normalized_key(value)
    for crop, aliases in CROP_ALIASES.items():
        if any(_normalized_key(alias) in text for alias in aliases):
            return crop
    return None


def _market_for_record(record: dict[str, Any]) -> str | None:
    market_value = _normalized_key(_field(record, "market", "mandi", "market_name"))
    return MARKET_ALIASES.get(market_value)


async def refresh_from_data_gov(crop: str) -> None:
    """Fetch the configured OGD resource; API errors leave the SQLite demo/cache usable."""
    if not DATA_GOV_API_KEY or not DATA_GOV_RESOURCE_ID:
        return
    now = asyncio.get_running_loop().time()
    if now - _last_refresh.get(crop, 0) < PRICE_REFRESH_SECONDS:
        return
    async with _refresh_lock:
        now = asyncio.get_running_loop().time()
        if now - _last_refresh.get(crop, 0) < PRICE_REFRESH_SECONDS:
            return
        _last_refresh[crop] = now
        url = f"{DATA_GOV_BASE_URL}/{DATA_GOV_RESOURCE_ID}"
        params = {
            "api-key": DATA_GOV_API_KEY,
            "format": "json",
            "offset": 0,
            "limit": 1000,
            "filters[State]": "Telangana",
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                payload = response.json()
            records = payload.get("records", payload.get("data", []))
            if not isinstance(records, list):
                raise ValueError("The OGD API response did not contain a records list")
            ingested = _save_ogd_records(records, requested_crop=crop)
            logger.info("OGD refresh for %s saved %s records", crop, ingested)
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            # data.gov.in requires the dataset's API to be enabled; demo data remains available.
            logger.warning("OGD refresh for %s failed; serving cached/demo prices: %s", crop, exc)


def _save_ogd_records(records: list[dict[str, Any]], requested_crop: str) -> int:
    count = 0
    with database() as db:
        for record in records:
            if not isinstance(record, dict):
                continue
            state = str(_field(record, "state", "state_name") or "").casefold()
            if state and "telangana" not in state:
                continue
            crop = _crop_for_record(_field(record, "commodity", "crop", "commodity_name"))
            if crop != requested_crop:
                continue
            market_name = _market_for_record(record)
            # We only rank markets for which the prototype has an explicit route distance.
            if not market_name:
                continue
            price = _number(_field(record, "modal_price", "modalprice", "modal price"))
            if price is None or price <= 0:
                continue
            district = str(_field(record, "district", "district_name") or MARKETS[market_name]["district"])
            price_date = _parse_date(_field(record, "arrival_date", "price_date", "date")).isoformat()
            db.execute(
                """INSERT INTO price_history(crop, market, district, price_date, modal_price, source)
                   VALUES (?, ?, ?, ?, ?, 'data.gov.in')
                   ON CONFLICT(crop, market, price_date, source) DO UPDATE SET
                     district = excluded.district, modal_price = excluded.modal_price""",
                (crop, market_name, district, price_date, price),
            )
            count += 1
    return count


def _latest_prices(crop: str, preferred_source: str) -> list[sqlite3.Row]:
    with database() as db:
        rows = db.execute(
            """SELECT crop, market, district, price_date, modal_price, source
               FROM price_history WHERE crop = ? AND source = ?
               ORDER BY price_date DESC""",
            (crop, preferred_source),
        ).fetchall()
    latest: dict[str, sqlite3.Row] = {}
    for row in rows:
        latest.setdefault(row["market"], row)
    return list(latest.values())


def _trend_for(crop: str, market: str, latest: sqlite3.Row) -> float | None:
    target = (date.fromisoformat(latest["price_date"]) - timedelta(days=7)).isoformat()
    with database() as db:
        previous = db.execute(
            """SELECT modal_price FROM price_history
               WHERE crop = ? AND market = ? AND source = ? AND price_date <= ?
               ORDER BY price_date DESC LIMIT 1""",
            (crop, market, latest["source"], target),
        ).fetchone()
    if not previous or not previous["modal_price"]:
        return None
    return round((latest["modal_price"] - previous["modal_price"]) / previous["modal_price"] * 100, 1)


def _build_recommendation(
    crop: str, origin: str, quantity: float, transport_rate: float
) -> dict[str, Any]:
    today = date.today()
    live_latest_date: date | None = None
    live_rows = _latest_prices(crop, "data.gov.in")
    for row in live_rows:
        row_date = date.fromisoformat(row["price_date"])
        if live_latest_date is None or row_date > live_latest_date:
            live_latest_date = row_date
    if live_latest_date and (today - live_latest_date).days <= 3:
        source = "data.gov.in"
        latest_rows = live_rows
    else:
        source = "demo"
        latest_rows = _latest_prices(crop, "demo")

    markets: list[dict[str, Any]] = []
    with database() as db:
        distances = {
            row["market"]: float(row["distance_km"])
            for row in db.execute(
                "SELECT market, distance_km FROM market_distances WHERE origin = ?", (origin,)
            )
        }
    for row in latest_rows:
        market_name = row["market"]
        if market_name not in distances:
            continue
        distance = distances[market_name]
        price = float(row["modal_price"])
        net = price - distance * transport_rate
        markets.append(
            {
                "name": market_name,
                "district": row["district"],
                "km": distance,
                "price": price,
                "trend": _trend_for(crop, market_name, row),
                "net": round(net, 2),
                "total": round(net * quantity, 2),
                "price_date": row["price_date"],
            }
        )
    markets.sort(key=lambda item: item["net"], reverse=True)
    return {
        "crop": crop,
        "origin": origin,
        "quantity_quintals": quantity,
        "transport_rate_per_km_quintal": transport_rate,
        "source": source,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "markets": markets,
        "best_market": markets[0]["name"] if markets else None,
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="MandiMitra API",
    description="Mandi price cache and transport-adjusted market recommendations.",
    version="1.0.0",
    lifespan=lifespan,
)
_configured_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

_local_origins = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

_production_origins = [
    "https://mandimitra2.vercel.app",
    "https://mandimitra2-780a93j1d-the-innovators13.vercel.app",

]

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(
        _local_origins + _production_origins + _configured_origins
    )),
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)
)


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(ROOT / "frontend" / "index.html")



@app.get("/script.js", include_in_schema=False)
def frontend_script() -> FileResponse:
    return FileResponse(ROOT / "frontend" / "script.js", media_type="text/javascript")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "database": str(DB_PATH),
        "data_gov_configured": bool(DATA_GOV_API_KEY and DATA_GOV_RESOURCE_ID),
        "price_source": "data.gov.in when configured and available; otherwise demo cache",
    }


@app.get("/api/recommendations")
async def recommendations(
    crop: Literal["tomato", "paddy", "chilli", "cotton", "maize"] = Query("tomato"),
    origin: Literal["Hyderabad", "Medchal", "Warangal", "Nizamabad"] = Query("Hyderabad"),
    quantity: float = Query(20, gt=0, le=10000),
    transport_rate: float = Query(1.5, ge=0, le=1000),
) -> dict[str, Any]:
    try:
        await refresh_from_data_gov(crop)
        result = _build_recommendation(crop, origin, quantity, transport_rate)
    except sqlite3.Error as exc:
        logger.exception("Could not read mandi price cache")
        raise HTTPException(status_code=503, detail="The local mandi price cache is unavailable") from exc
    if not result["markets"]:
        raise HTTPException(status_code=404, detail="No market prices are available for this crop")
    return result


@app.get("/api/crops")
def crops() -> dict[str, list[str]]:
    return {"crops": list(ALLOWED_CROPS)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
