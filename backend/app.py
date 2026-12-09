"""Mandi Mitra: a small, transparent mandi price comparison MVP."""

from __future__ import annotations

import json
import math
import os
import csv
import html
import io
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT.parent / "frontend"


# Complete Telangana LGD-derived village directory bundled with the application.
TELANGANA_VILLAGES_PATH = ROOT / "data" / "telangana_villages.json"
try:
    with TELANGANA_VILLAGES_PATH.open("r", encoding="utf-8") as _f:
        TELANGANA_VILLAGES: list[dict[str, Any]] = json.load(_f)
except (OSError, json.JSONDecodeError):
    TELANGANA_VILLAGES = []
load_dotenv(ROOT / ".env")
DEFAULT_DB_PATH = Path("/tmp/mandi_cache.sqlite3") if os.getenv("VERCEL") else ROOT / "mandi_cache.sqlite3"
DB_PATH = Path(os.getenv("MANDI_DB_PATH", str(DEFAULT_DB_PATH)))
API_KEY = os.getenv("DATA_GOV_IN_API_KEY", "").strip()
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
RESOURCE_PAGE = "https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi"
ROAD_DISTANCE_FACTOR = 1.25  # straight-line distance -> estimated road distance
MAX_DISTANCE_KM = 300

app = FastAPI(title="Mandi Mitra", description="Compare mandi prices after estimated transport cost")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# Coordinates are approximate market/district centres for this MVP. Add or correct
# entries after checking with local farmers and mandi operators.
LOCATIONS: dict[str, dict[str, Any]] = {
    "Medchal": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Hyderabad": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4867},    "Rangareddy": {"district": "Rangareddy", "state": "Telangana", "lat": 17.2500, "lon": 78.2500},
    "Adilabad": {"district": "Adilabad", "state": "Telangana", "lat": 19.6641, "lon": 78.5320},
    "Bhadradri Kothagudem": {"district": "Bhadradri Kothagudem", "state": "Telangana", "lat": 17.5510, "lon": 80.6190},
    "Hanumakonda": {"district": "Hanumakonda", "state": "Telangana", "lat": 18.0066, "lon": 79.5588},
    "Jagtial": {"district": "Jagtial", "state": "Telangana", "lat": 18.7947, "lon": 78.9166},
    "Jangaon": {"district": "Jangaon", "state": "Telangana", "lat": 17.7260, "lon": 79.1520},
    "Jayashankar Bhupalpally": {"district": "Jayashankar Bhupalpally", "state": "Telangana", "lat": 18.4300, "lon": 79.8600},
    "Jogulamba Gadwal": {"district": "Jogulamba Gadwal", "state": "Telangana", "lat": 16.2333, "lon": 77.8050},
    "Kamareddy": {"district": "Kamareddy", "state": "Telangana", "lat": 18.3210, "lon": 78.3370},
    "Kumuram Bheem": {"district": "Kumuram Bheem", "state": "Telangana", "lat": 19.3600, "lon": 79.2800},
    "Mahabubabad": {"district": "Mahabubabad", "state": "Telangana", "lat": 17.5970, "lon": 80.0050},
    "Mahabubnagar": {"district": "Mahabubnagar", "state": "Telangana", "lat": 16.7370, "lon": 78.0080},
    "Mancherial": {"district": "Mancherial", "state": "Telangana", "lat": 19.3070, "lon": 79.4590},
    "Medak": {"district": "Medak", "state": "Telangana", "lat": 18.0460, "lon": 78.2630},
    "Medchal-Malkajgiri": {"district": "Medchal-Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Mulugu": {"district": "Mulugu", "state": "Telangana", "lat": 18.1900, "lon": 79.9400},
    "Nagarkurnool": {"district": "Nagarkurnool", "state": "Telangana", "lat": 16.4800, "lon": 78.3200},
    "Narayanpet": {"district": "Narayanpet", "state": "Telangana", "lat": 16.7470, "lon": 77.4950},
    "Nirmal": {"district": "Nirmal", "state": "Telangana", "lat": 19.0965, "lon": 78.3440},
    "Peddapalli": {"district": "Peddapalli", "state": "Telangana", "lat": 18.6150, "lon": 79.3790},
    "Rajanna Sircilla": {"district": "Rajanna Sircilla", "state": "Telangana", "lat": 18.3880, "lon": 78.8100},
    "Sangareddy": {"district": "Sangareddy", "state": "Telangana", "lat": 17.6230, "lon": 78.0860},
    "Suryapet": {"district": "Suryapet", "state": "Telangana", "lat": 17.1400, "lon": 79.6200},
    "Vikarabad": {"district": "Vikarabad", "state": "Telangana", "lat": 17.3380, "lon": 77.9040},
    "Wanaparthy": {"district": "Wanaparthy", "state": "Telangana", "lat": 16.3700, "lon": 78.0600},
    "Yadadri Bhuvanagiri": {"district": "Yadadri Bhuvanagiri", "state": "Telangana", "lat": 17.5150, "lon": 78.8860},
    "Siddipet": {"district": "Siddipet", "state": "Telangana", "lat": 18.1018, "lon": 78.8520},
    "Karimnagar": {"district": "Karimnagar", "state": "Telangana", "lat": 18.4386, "lon": 79.1288},
    "Warangal": {"district": "Warangal", "state": "Telangana", "lat": 17.9689, "lon": 79.5941},
    "Nalgonda": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Khammam": {"district": "Khammam", "state": "Telangana", "lat": 17.2473, "lon": 80.1514},
    "Nizamabad": {"district": "Nizamabad", "state": "Telangana", "lat": 18.6725, "lon": 78.0941},
}

MANDIS: dict[str, dict[str, Any]] = {
    "Medchal": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.6299, "lon": 78.4814},
    "Bowenpally": {"district": "Hyderabad", "state": "Telangana", "lat": 17.4897, "lon": 78.4830},
    "Erragadda": {"district": "Hyderabad", "state": "Telangana", "lat": 17.4560, "lon": 78.4300},
    "Shamirpet": {"district": "Medchal–Malkajgiri", "state": "Telangana", "lat": 17.5940, "lon": 78.5730},
    "Siddipet": {"district": "Siddipet", "state": "Telangana", "lat": 18.1018, "lon": 78.8520},
    "Karimnagar": {"district": "Karimnagar", "state": "Telangana", "lat": 18.4386, "lon": 79.1288},
    "Warangal": {"district": "Warangal", "state": "Telangana", "lat": 17.9689, "lon": 79.5941},
    "Jangaon": {"district": "Jangaon", "state": "Telangana", "lat": 17.7260, "lon": 79.1520},
    "Nalgonda": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Suryapet": {"district": "Suryapet", "state": "Telangana", "lat": 17.1400, "lon": 79.6200},
    "Khammam": {"district": "Khammam", "state": "Telangana", "lat": 17.2473, "lon": 80.1514},
    "Nizamabad": {"district": "Nizamabad", "state": "Telangana", "lat": 18.6725, "lon": 78.0941},
    "Mancherial": {"district": "Mancherial", "state": "Telangana", "lat": 19.3070, "lon": 79.4590},
    "Guntur": {"district": "Guntur", "state": "Andhra Pradesh", "lat": 16.3067, "lon": 80.4365},
    "Vijayawada": {"district": "NTR", "state": "Andhra Pradesh", "lat": 16.5062, "lon": 80.6480},
    "Adilabad": {"district": "Adilabad", "state": "Telangana", "lat": 19.6641, "lon": 78.5320},
    "Vanasthalipuram": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3410, "lon": 78.5620},
    "Gudimalkapur": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4510},
    "Falaknuma": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3310, "lon": 78.4680},
    "Chevella": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3120, "lon": 78.1360},
    "Mehdipatnam": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3930, "lon": 78.4320},
    "Mahboob Mansion": {"district": "Hyderabad", "state": "Telangana", "lat": 17.3610, "lon": 78.4810},
    "L B Nagar": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3460, "lon": 78.5580},
    "Saroornagar": {"district": "Rangareddy", "state": "Telangana", "lat": 17.3500, "lon": 78.5260},
    "Sattupalli": {"district": "Khammam", "state": "Telangana", "lat": 17.2190, "lon": 80.8690},
    "Vantamamidi": {"district": "Siddipet", "state": "Telangana", "lat": 18.1120, "lon": 78.8460},
    "Mahabubnagar": {"district": "Mahbubnagar", "state": "Telangana", "lat": 16.7370, "lon": 78.0080},
    "Venkateswarnagar": {"district": "Nalgonda", "state": "Telangana", "lat": 17.0575, "lon": 79.2690},
    "Boath": {"district": "Adilabad", "state": "Telangana", "lat": 19.2300, "lon": 78.4300},
    "Nuguru Charla": {"district": "Bhadradri Kothagudem", "state": "Telangana", "lat": 17.5600, "lon": 80.8800},
    "Bhainsa": {"district": "Nirmal", "state": "Telangana", "lat": 19.1000, "lon": 77.9600},
    "Zaheerabad": {"district": "Sangareddy", "state": "Telangana", "lat": 17.6800, "lon": 77.6100},
    "Badepally": {"district": "Mahbubnagar", "state": "Telangana", "lat": 16.7400, "lon": 78.1100},
    "Luxettipet": {"district": "Mancherial", "state": "Telangana", "lat": 18.8700, "lon": 79.9200},
    "Bellampally": {"district": "Mancherial", "state": "Telangana", "lat": 19.0600, "lon": 79.4900},
    "Kesamudram": {"district": "Mahabubabad", "state": "Telangana", "lat": 17.5900, "lon": 79.8900},
    "Wanaparthy": {"district": "Wanaparthy", "state": "Telangana", "lat": 16.3700, "lon": 78.0600},
    "Nagarkurnool": {"district": "Nagarkurnool", "state": "Telangana", "lat": 16.4800, "lon": 78.3200},
}

MARKET_ALIASES = {
    "mahboob manison": "Mahboob Mansion",
    "pavilion ground khammam": "Khammam",
    "sattupalli ramalayam": "Sattupalli",}

CROPS: dict[str, dict[str, Any]] = {
    "tomato": {"label": "Tomato", "api_name": "Tomato"},
    "onion": {"label": "Onion", "api_name": "Onion"},
    "green_chilli": {"label": "Green chilli", "api_name": "Green Chilli"},
    "paddy": {"label": "Paddy", "api_name": "Paddy(Dhan)(Common)"},
    "maize": {"label": "Maize", "api_name": "Maize"},
    "groundnut": {"label": "Groundnut", "api_name": "Groundnut"},    "turmeric": {"label": "Turmeric", "api_name": "Turmeric"},
    "cotton": {"label": "Cotton", "api_name": "Cotton", "api_aliases": ["Cotton (Kapas)"]},
    "red_chilli": {"label": "Red chilli", "api_name": "Chilli Red", "api_aliases": ["Chilli Red", "Chilli Dry"]},
    "red_gram": {"label": "Red gram", "api_name": "Arhar (Tur/Red Gram)", "api_aliases": ["Arhar (Tur/Red Gram)"]},
    "green_gram": {"label": "Green gram", "api_name": "Green Gram (Moong)(Whole)", "api_aliases": ["Green Gram", "Moong"]},
    "black_gram": {"label": "Black gram", "api_name": "Black Gram (Urd Beans)(Whole)", "api_aliases": ["Black Gram", "Urad"]},
    "soybean": {"label": "Soybean", "api_name": "Soyabean", "api_aliases": ["Soybean", "Soyabean"]},
    "jowar": {"label": "Jowar", "api_name": "Jowar(Sorghum)", "api_aliases": ["Jowar", "Sorghum"]},
    "bajra": {"label": "Bajra", "api_name": "Bajra(Pearl Millet/Cumbu)", "api_aliases": ["Bajra", "Pearl Millet"]},
    "castor": {"label": "Castor seed", "api_name": "Castor Seed", "api_aliases": ["Castor"]},
    "sesame": {"label": "Sesame", "api_name": "Sesamum(Sesame,Gingelly,Til)", "api_aliases": ["Sesame", "Gingelly", "Til"]},
    "sunflower": {"label": "Sunflower", "api_name": "Sunflower"},
    "bengal_gram": {"label": "Bengal gram", "api_name": "Bengal Gram(Gram)(Whole)", "api_aliases": ["Bengal Gram", "Chana"]},
    "banana": {"label": "Banana", "api_name": "Banana"},
    "mango": {"label": "Mango", "api_name": "Mango"},
    "potato": {"label": "Potato", "api_name": "Potato"},
}


# Additional common fruits and vegetables recognised by universal search.
# They appear only when an official or otherwise recorded price exists; no demo prices are fabricated.
CROPS.update({
    "brinjal": {"label": "Brinjal", "api_name": "Brinjal"},
    "cabbage": {"label": "Cabbage", "api_name": "Cabbage"},
    "cauliflower": {"label": "Cauliflower", "api_name": "Cauliflower"},
    "carrot": {"label": "Carrot", "api_name": "Carrot"},
    "okra": {"label": "Okra / Lady's finger", "api_name": "Bhindi"},
    "cucumber": {"label": "Cucumber", "api_name": "Cucumbar(Kheera)"},
    "bottle_gourd": {"label": "Bottle gourd", "api_name": "Bottle gourd"},
    "bitter_gourd": {"label": "Bitter gourd", "api_name": "Bitter gourd"},
    "ridge_gourd": {"label": "Ridge gourd", "api_name": "Ridge gourd"},
    "pumpkin": {"label": "Pumpkin", "api_name": "Pumpkin"},
    "beans": {"label": "Beans", "api_name": "Beans"},
    "peas": {"label": "Peas", "api_name": "Peas Wet"},
    "capsicum": {"label": "Capsicum", "api_name": "Capsicum"},
    "garlic": {"label": "Garlic", "api_name": "Garlic"},
    "ginger": {"label": "Ginger", "api_name": "Ginger(Dry)"},
    "apple": {"label": "Apple", "api_name": "Apple"},
    "grapes": {"label": "Grapes", "api_name": "Grapes"},
    "papaya": {"label": "Papaya", "api_name": "Papaya"},
    "guava": {"label": "Guava", "api_name": "Guava"},
    "orange": {"label": "Orange", "api_name": "Orange"},
    "watermelon": {"label": "Watermelon", "api_name": "Water Melon"},
    "pomegranate": {"label": "Pomegranate", "api_name": "Pomegranate"},
    "lemon": {"label": "Lemon", "api_name": "Lemon"},
    "sweet_lime": {"label": "Sweet lime", "api_name": "Mosambi"},
    "pineapple": {"label": "Pineapple", "api_name": "Pineapple"},
    "jackfruit": {"label": "Jackfruit", "api_name": "Jack Fruit"},
    "sapota": {"label": "Sapota", "api_name": "Sapota"},
    "chikoo": {"label": "Chikoo", "api_name": "Sapota"},
})

ALIASES = {
    "tomato": "tomato", "టమాటా": "tomato", "టమాట": "tomato", "टमाटर": "tomato",
    "onion": "onion", "ఉల్లిపాయ": "onion", "ఉల్లిగడ్డ": "onion", "प्याज": "onion", "प्याज़": "onion",
    "green chilli": "green_chilli", "green chili": "green_chilli", "మిర్చి": "green_chilli", "పచ్చిమిర్చి": "green_chilli", "हरी मिर्च": "green_chilli", "मिर्च": "green_chilli",
    "paddy": "paddy", "rice": "paddy", "వరి": "paddy", "धान": "paddy", "चावल": "paddy",
    "maize": "maize", "corn": "maize", "మొక్కజొన్న": "maize", "मक्का": "maize",
    "groundnut": "groundnut", "peanut": "groundnut", "వేరుశెనగ": "groundnut", "मूंगफली": "groundnut",    "turmeric": "turmeric", "పసుపు": "turmeric", "हल्दी": "turmeric",
    "cotton": "cotton", "పత్తి": "cotton", "कपास": "cotton",
    "red chilli": "red_chilli", "red chili": "red_chilli", "ఎండుమిర్చి": "red_chilli", "लाल मिर्च": "red_chilli",
    "red gram": "red_gram", "arhar": "red_gram", "కంది": "red_gram", "अरहर": "red_gram",
    "green gram": "green_gram", "moong": "green_gram", "పెసలు": "green_gram", "मूंग": "green_gram",
    "black gram": "black_gram", "urad": "black_gram", "మినుములు": "black_gram", "उड़द": "black_gram",
    "soybean": "soybean", "soyabean": "soybean", "సోయాబీన్": "soybean", "सोयाबीन": "soybean",
    "jowar": "jowar", "sorghum": "jowar", "జొన్న": "jowar", "ज्वार": "jowar",
    "bajra": "bajra", "pearl millet": "bajra", "సజ్జలు": "bajra", "बाजरा": "bajra",
    "castor": "castor", "castor seed": "castor", "ఆముదం": "castor", "अरंडी": "castor",
    "sesame": "sesame", "gingelly": "sesame", "til": "sesame", "నువ్వులు": "sesame", "तिल": "sesame",
    "sunflower": "sunflower", "పొద్దుతిరుగుడు": "sunflower", "सूरजमुखी": "sunflower",
    "bengal gram": "bengal_gram", "chana": "bengal_gram", "శనగలు": "bengal_gram", "चना": "bengal_gram",
    "banana": "banana", "అరటి": "banana", "केला": "banana",
    "mango": "mango", "మామిడి": "mango", "आम": "mango",
    "potato": "potato", "బంగాళాదుంప": "potato", "आलू": "potato",
    "brinjal": "brinjal", "eggplant": "brinjal", "వంకాయ": "brinjal", "बैंगन": "brinjal",
    "cabbage": "cabbage", "క్యాబేజీ": "cabbage", "पत्ता गोभी": "cabbage",
    "cauliflower": "cauliflower", "కాలీఫ్లవర్": "cauliflower", "फूलगोभी": "cauliflower",
    "carrot": "carrot", "క్యారెట్": "carrot", "गाजर": "carrot",
    "okra": "okra", "bhindi": "okra", "lady finger": "okra", "బెండకాయ": "okra", "भिंडी": "okra",
    "cucumber": "cucumber", "దోసకాయ": "cucumber", "खीरा": "cucumber",
    "bottle gourd": "bottle_gourd", "సొరకాయ": "bottle_gourd", "लौकी": "bottle_gourd",
    "bitter gourd": "bitter_gourd", "కాకరకాయ": "bitter_gourd", "करेला": "bitter_gourd",
    "ridge gourd": "ridge_gourd", "బీరకాయ": "ridge_gourd", "तुरई": "ridge_gourd",
    "pumpkin": "pumpkin", "గుమ్మడికాయ": "pumpkin", "कद्दू": "pumpkin",
    "beans": "beans", "చిక్కుడు": "beans", "सेम": "beans", "peas": "peas", "బఠాణీ": "peas", "मटर": "peas",
    "capsicum": "capsicum", "క్యాప్సికమ్": "capsicum", "शिमला मिर्च": "capsicum",
    "garlic": "garlic", "వెల్లుల్లి": "garlic", "लहसुन": "garlic", "ginger": "ginger", "అల్లం": "ginger", "अदरक": "ginger",
    "apple": "apple", "ఆపిల్": "apple", "सेब": "apple", "grapes": "grapes", "ద్రాక్ష": "grapes", "अंगूर": "grapes",
    "papaya": "papaya", "బొప్పాయి": "papaya", "पपीता": "papaya", "guava": "guava", "జామ": "guava", "अमरूद": "guava",
    "orange": "orange", "నారింజ": "orange", "संतरा": "orange", "watermelon": "watermelon", "పుచ్చకాయ": "watermelon", "तरबूज": "watermelon",
    "pomegranate": "pomegranate", "దానిమ్మ": "pomegranate", "अनार": "pomegranate", "lemon": "lemon", "నిమ్మకాయ": "lemon", "नींबू": "lemon",
    "sweet lime": "sweet_lime", "mosambi": "sweet_lime", "బత్తాయి": "sweet_lime", "मौसंबी": "sweet_lime",
    "pineapple": "pineapple", "అనాస": "pineapple", "अनानास": "pineapple", "jackfruit": "jackfruit", "పనస": "jackfruit", "कटहल": "jackfruit",
    "sapota": "sapota", "chikoo": "chikoo", "సపోటా": "sapota", "चीकू": "chikoo",
}


def connect_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS prices (
        id INTEGER PRIMARY KEY,
        crop TEXT NOT NULL,
        mandi TEXT NOT NULL,
        state TEXT NOT NULL,
        district TEXT NOT NULL,
        price_date TEXT NOT NULL,
        min_price REAL,
        max_price REAL,
        modal_price REAL NOT NULL,
        source TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(crop, mandi, price_date, source)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""")
    db.commit()
    return db


def seed_demo_data() -> None:
    """Create explicitly labelled sample records so the interface works offline."""
    baselines = {
        "tomato": {"Medchal": 1550, "Bowenpally": 1720, "Erragadda": 1640, "Shamirpet": 1480, "Warangal": 1830, "Siddipet": 1780},
        "onion": {"Medchal": 2100, "Bowenpally": 2250, "Erragadda": 2200, "Shamirpet": 2050, "Warangal": 2310, "Siddipet": 2180},
        "green_chilli": {"Medchal": 3900, "Bowenpally": 4200, "Erragadda": 4050, "Shamirpet": 3850, "Warangal": 4340, "Siddipet": 4150},
        "paddy": {"Medchal": 2250, "Bowenpally": 2290, "Erragadda": 2260, "Shamirpet": 2210, "Warangal": 2330, "Siddipet": 2300},
        "maize": {"Medchal": 2050, "Bowenpally": 2140, "Erragadda": 2090, "Shamirpet": 2000, "Warangal": 2180, "Siddipet": 2120},
        "groundnut": {"Medchal": 5700, "Bowenpally": 5850, "Erragadda": 5780, "Shamirpet": 5600, "Warangal": 5920, "Siddipet": 5810},        "turmeric": {"Medchal": 6800, "Bowenpally": 7040, "Erragadda": 6950, "Shamirpet": 6700, "Warangal": 7120, "Siddipet": 7010},
        "cotton": {"Medchal": 7200, "Bowenpally": 7350, "Erragadda": 7280, "Warangal": 7480, "Siddipet": 7400},
        "red_chilli": {"Medchal": 9200, "Bowenpally": 9600, "Erragadda": 9450, "Warangal": 9900, "Siddipet": 9720},
        "red_gram": {"Medchal": 6100, "Bowenpally": 6250, "Erragadda": 6180, "Warangal": 6400, "Siddipet": 6320},
        "green_gram": {"Medchal": 7100, "Bowenpally": 7250, "Erragadda": 7180, "Warangal": 7400, "Siddipet": 7320},
        "black_gram": {"Medchal": 6800, "Bowenpally": 6950, "Erragadda": 6880, "Warangal": 7100, "Siddipet": 7020},
        "soybean": {"Medchal": 4300, "Bowenpally": 4450, "Erragadda": 4380, "Warangal": 4600, "Siddipet": 4520},
        "jowar": {"Medchal": 2850, "Bowenpally": 3000, "Erragadda": 2930, "Warangal": 3150, "Siddipet": 3070},
        "bajra": {"Medchal": 2400, "Bowenpally": 2550, "Erragadda": 2480, "Warangal": 2700, "Siddipet": 2620},
        "castor": {"Medchal": 5400, "Bowenpally": 5550, "Erragadda": 5480, "Warangal": 5700, "Siddipet": 5620},
        "sesame": {"Medchal": 7600, "Bowenpally": 7750, "Erragadda": 7680, "Warangal": 7900, "Siddipet": 7820},
        "sunflower": {"Medchal": 5900, "Bowenpally": 6050, "Erragadda": 5980, "Warangal": 6200, "Siddipet": 6120},
        "bengal_gram": {"Medchal": 5200, "Bowenpally": 5350, "Erragadda": 5280, "Warangal": 5500, "Siddipet": 5420},
        "banana": {"Medchal": 1800, "Bowenpally": 1950, "Erragadda": 1880, "Warangal": 2100, "Siddipet": 2020},
        "mango": {"Medchal": 3200, "Bowenpally": 3350, "Erragadda": 3280, "Warangal": 3500, "Siddipet": 3420},
        "potato": {"Medchal": 2100, "Bowenpally": 2250, "Erragadda": 2180, "Warangal": 2400, "Siddipet": 2320},
    }
    # Small synthetic movements are only for trying the UI; every result carries
    # source=demo and the page shows a prominent sample-data notice.
    db = connect_db()
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    for crop, markets in baselines.items():
        for mandi, base in markets.items():
            for age in range(13, -1, -1):
                day = date.today() - timedelta(days=age)
                wave = (((age * 7 + len(mandi) * 3 + len(crop)) % 9) - 4) * 0.009
                drift = (13 - age) * (0.0015 if (len(mandi) + len(crop)) % 2 else -0.001)
                modal = round(base * (1 + wave + drift))
                db.execute("""INSERT OR IGNORE INTO prices
                    (crop, mandi, state, district, price_date, min_price, max_price, modal_price, source, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'demo', ?)""",
                    (crop, mandi, MANDIS[mandi]["state"], MANDIS[mandi]["district"], day.isoformat(),
                     round(modal * .93), round(modal * 1.07), modal, now))
    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('demo_snapshot_created',?)", (now,))
    db.commit()
    db.close()


def parse_price_date(value: str) -> str:
    value = (value or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"Unsupported arrival date: {value}")


def number(value: Any) -> float | None:
    try:
        result = float(str(value).replace(",", "").strip())
        return result if math.isfinite(result) and result > 0 else None
    except (TypeError, ValueError):
        return None


def official_download_url() -> str:
    """Use a personal key when supplied, otherwise follow the official page's CSV link."""
    params: dict[str, str] = {"offset": "0", "limit": "all", "format": "csv"}
    if API_KEY:
        params["api-key"] = API_KEY
        return f"{API_URL}?{urllib.parse.urlencode(params)}"

    page_request = urllib.request.Request(RESOURCE_PAGE, headers={"User-Agent": "MandiMitra/0.1"})
    with urllib.request.urlopen(page_request, timeout=20) as response:
        page = response.read().decode("utf-8", "replace")
    page = html.unescape(page).replace("\\u002F", "/")
    match = re.search(rf"api\.data\.gov\.in/resource/{re.escape(RESOURCE_ID)}\?api-key=([^&\"\\]+)", page, re.I)
    if not match:
        raise RuntimeError("The official resource page did not provide a CSV download URL.")
    params["api-key"] = match.group(1)
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def fetch_current_snapshot() -> list[dict[str, str]]:
    request = urllib.request.Request(
        official_download_url(),
        headers={"User-Agent": "MandiMitra/0.1", "Accept": "text/csv"},
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        content = response.read().decode("utf-8-sig", "replace")
    return list(csv.DictReader(io.StringIO(content)))


def field_value(row: dict[str, Any], *names: str) -> str:
    lowered = {str(key).casefold(): value for key, value in row.items()}
    for name in names:
        value = lowered.get(name.casefold())
        if value is not None:
            return str(value).strip()
    return ""


def normalized_name(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.casefold())).strip()


def crop_from_official_name(value: str) -> str | None:
    normalized = normalized_name(value)
    if normalized in {"green chili", "green chilli", "green chilly", "green chillies"}:
        return "green_chilli"
    for crop_id, crop in CROPS.items():
        official_names = [crop["label"], crop["api_name"]]
        official_names.extend(crop.get("api_aliases", []))
        if normalized in {normalized_name(name) for name in official_names}:
            return crop_id
    return None


def canonical_mandi(value: str) -> str | None:
    normalized = normalized_name(value)
    if normalized in MARKET_ALIASES:
        return MARKET_ALIASES[normalized]
    stripped = re.sub(r"\b(apmc|rbz|rythu bazar)\b", " ", normalized)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    if stripped in MARKET_ALIASES:
        return MARKET_ALIASES[stripped]
    for mandi in MANDIS:
        if normalized_name(mandi) == stripped:
            return mandi
    return None


def commodity_key(value: str) -> str:
    """Stable searchable key for any commodity name published by the official feed."""
    normalized = normalized_name(value)
    return re.sub(r"_+", "_", normalized.replace(" ", "_")).strip("_")


def refresh_cache() -> dict[str, Any]:
    try:
        records = fetch_current_snapshot()
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, csv.Error) as exc:
        return {
            "ok": False, "updated": 0,
            "message": "Could not download the official data.gov.in snapshot. Check the connection or configure a personal API key.",
            "error_type": type(exc).__name__,
        }

    updated = 0
    markets: set[str] = set()
    states: set[str] = set()
    commodities: set[str] = set()
    dates: set[str] = set()
    skipped = 0
    db = connect_db()
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")

    # Do not filter by a hard-coded crop list, state list, or known mandi list.
    # Store all valid rows from the official national daily mandi snapshot.
    for row in records:
        state = field_value(row, "State", "state")
        district = field_value(row, "District", "district")
        mandi = field_value(row, "Market", "market")
        commodity = field_value(row, "Commodity", "commodity")
        if not all((state, district, mandi, commodity)):
            skipped += 1
            continue

        crop = crop_from_official_name(commodity) or commodity_key(commodity)
        if not crop:
            skipped += 1
            continue

        modal = number(field_value(row, "Modal_x0020_Price", "Modal Price", "modal_price"))
        if modal is None:
            skipped += 1
            continue
        try:
            row_date = parse_price_date(field_value(row, "Arrival_Date", "Arrival Date", "arrival_date"))
        except ValueError:
            skipped += 1
            continue
        low = number(field_value(row, "Min_x0020_Price", "Min Price", "min_price"))
        high = number(field_value(row, "Max_x0020_Price", "Max Price", "max_price"))

        # Preserve official spelling for market, district, state and commodity.
        db.execute("""INSERT INTO prices
            (crop, mandi, state, district, price_date, min_price, max_price, modal_price, source, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'data.gov.in', ?)
            ON CONFLICT(crop, mandi, price_date, source) DO UPDATE SET
            state=excluded.state, district=excluded.district,
            min_price=excluded.min_price, max_price=excluded.max_price,
            modal_price=excluded.modal_price, updated_at=excluded.updated_at""",
            (crop, mandi, state, district, row_date, low, high, modal, stamp))

        # Make all newly discovered official commodities searchable in this process.
        CROPS.setdefault(crop, {"label": commodity, "api_name": commodity})
        updated += 1
        markets.add(f"{state}|{district}|{mandi}")
        states.add(state)
        commodities.add(crop)
        dates.add(row_date)

    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('last_refresh',?)", (stamp,))
    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('official_source','data.gov.in AGMARKNET current daily mandi prices') ")
    db.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('official_skipped_rows',?)", (str(skipped),))
    db.commit()
    db.close()
    return {
        "ok": updated > 0,
        "updated": updated,
        "markets": len(markets),
        "states": len(states),
        "commodities": len(commodities),
        "skipped_rows": skipped,
        "data_as_of": max(dates) if dates else None,
        "message": "Official national daily mandi data cached." if updated else "No valid official rows were imported. Check the source CSV field names and download response.",
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    delta_p, delta_l = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(delta_p / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(delta_l / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def trend_for(rows: list[sqlite3.Row]) -> dict[str, Any]:
    # One modal price per available arrival date. Repeated refreshes replace rows.
    points = sorted({row["price_date"]: float(row["modal_price"]) for row in rows}.items())
    if len(points) < 4:
        return {"direction": "insufficient", "change_pct": None, "days": len(points)}
    points = points[-14:]
    midpoint = max(1, len(points) - min(7, len(points) // 2))
    previous = [p for _, p in points[:midpoint]]
    recent = [p for _, p in points[midpoint:]]
    if not previous or not recent:
        return {"direction": "insufficient", "change_pct": None, "days": len(points)}
    change = (sum(recent) / len(recent) - sum(previous) / len(previous)) / (sum(previous) / len(previous)) * 100
    direction = "rising" if change > 1.5 else "falling" if change < -1.5 else "steady"
    return {"direction": direction, "change_pct": round(change, 1), "days": len(points)}


@app.on_event("startup")
def startup() -> None:
    seed_demo_data()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/crops")
def get_crops() -> list[dict[str, str]]:
    return [{"id": key, "name": crop["label"]} for key, crop in CROPS.items()]


@app.get("/api/official-commodities")
def get_official_commodities() -> dict[str, Any]:
    """Return every distinct commodity present in the official price cache."""
    db = connect_db()
    keys = [r["crop"] for r in db.execute(
        "SELECT DISTINCT crop FROM prices WHERE source='data.gov.in' ORDER BY crop"
    ).fetchall()]
    db.close()
    items = []
    for key in keys:
        details = CROPS.get(key, {"label": key.replace("_", " ").title()})
        items.append({"id": key, "name": details["label"]})
    return {"source": "data.gov.in", "count": len(items), "commodities": items}


@app.get("/api/locations")
def get_locations() -> list[dict[str, Any]]:
    return [{"name": name, **details} for name, details in LOCATIONS.items() if name != "Medchal"]




@app.get("/api/telangana/locations")
def search_telangana_locations(
    q: str = Query("", max_length=100),
    district: str | None = Query(None, max_length=100),
    mandal: str | None = Query(None, max_length=100),
    limit: int = Query(50, ge=1, le=500),
) -> dict[str, Any]:
    """Search bundled Telangana district, mandal and village records."""
    q_norm = normalized_name(q) if q else ""
    district_norm = normalized_name(district) if district else ""
    mandal_norm = normalized_name(mandal) if mandal else ""
    matches = []
    for item in TELANGANA_VILLAGES:
        if district_norm and normalized_name(item["district"]) != district_norm:
            continue
        if mandal_norm and normalized_name(item["mandal"]) != mandal_norm:
            continue
        searchable = " ".join(str(item.get(k) or "") for k in ("district", "mandal", "village", "village_native", "pincode"))
        if q_norm and q_norm not in normalized_name(searchable):
            continue
        matches.append(item)
        if len(matches) >= limit:
            break
    return {
        "state": "Telangana",
        "count": len(matches),
        "total_records": len(TELANGANA_VILLAGES),
        "districts": sorted({x["district"] for x in TELANGANA_VILLAGES}),
        "results": matches,
    }


@app.get("/api/status")
def get_status() -> dict[str, Any]:
    db = connect_db()
    counts = {row["source"]: row["n"] for row in db.execute("SELECT source, COUNT(*) AS n FROM prices GROUP BY source")}
    last = db.execute("SELECT value FROM metadata WHERE key='last_refresh'").fetchone()
    official = counts.get("data.gov.in", 0) > 0
    official_stats = db.execute("""SELECT COUNT(DISTINCT crop) AS commodities,
        COUNT(DISTINCT state || '|' || district || '|' || mandi) AS markets,
        COUNT(DISTINCT state) AS states FROM prices WHERE source='data.gov.in'""").fetchone()
    db.close()
    return {
        "mode": "official" if official else "demo",
        "api_key_configured": bool(API_KEY),
        "last_refresh": last["value"] if last else None,
        "official_rows": counts.get("data.gov.in", 0),
        "official_commodities": official_stats["commodities"],
        "official_markets": official_stats["markets"],
        "official_states": official_stats["states"],
        "demo_rows": counts.get("demo", 0),
        "message": "Official data cached from data.gov.in." if official else "Illustrative sample prices are shown. Refresh to download the official daily snapshot; a personal API key is a fallback if the public download is unavailable.",
    }


@app.post("/api/refresh")
def refresh() -> dict[str, Any]:
    return refresh_cache()


@app.get("/api/recommendations")
def recommendations(
    crop: str = Query(...),
    quantity: float = Query(..., gt=0, le=10000),
    location: str = Query(...),
    transport_rate: float = Query(1.5, ge=0, le=100),
) -> dict[str, Any]:
    crop_id = ALIASES.get(crop.strip().casefold(), crop.strip().casefold())
    if crop_id not in CROPS:
        raise HTTPException(status_code=422, detail="Choose one of the supported crops.")
    place_key = next((key for key in LOCATIONS if key.casefold() == location.strip().casefold()), None)
    if not place_key:
        raise HTTPException(status_code=422, detail={"message": "Choose a supported village or district centre.", "locations": list(LOCATIONS)})
    place = LOCATIONS[place_key]
    db = connect_db()
    official_rows = db.execute("SELECT COUNT(*) n FROM prices WHERE crop=? AND source='data.gov.in'", (crop_id,)).fetchone()["n"]
    source = "data.gov.in" if official_rows else "demo"
    all_rows = db.execute("SELECT * FROM prices WHERE crop=? AND source=? ORDER BY price_date", (crop_id, source)).fetchall()
    db.close()

    by_market: dict[str, list[sqlite3.Row]] = {}
    for row in all_rows:
        if row["mandi"] in MANDIS:
            by_market.setdefault(row["mandi"], []).append(row)
    items: list[dict[str, Any]] = []
    for mandi, rows in by_market.items():
        market = MANDIS[mandi]
        road_distance = haversine_km(place["lat"], place["lon"], market["lat"], market["lon"]) * ROAD_DISTANCE_FACTOR
        if road_distance > MAX_DISTANCE_KM:
            continue
        display_distance_km = round(road_distance)
        latest = rows[-1]
        price = float(latest["modal_price"])
        transport_per_quintal = display_distance_km * transport_rate
        transport_total = transport_per_quintal * quantity
        gross = price * quantity
        net = gross - transport_total
        items.append({
            "mandi": mandi,
            "district": market["district"],
            "state": market["state"],
            "distance_km": display_distance_km,
            "price_date": latest["price_date"],
            "modal_price": round(price, 2),
            "gross_total": round(gross),
            "transport_cost": round(transport_total),
            "net_total": round(net),
            "net_per_quintal": round(net / quantity, 2),
            "trend": trend_for(rows),
            "source": source,
        })
    items.sort(key=lambda item: item["net_total"], reverse=True)
    if not items:
        raise HTTPException(status_code=404, detail="No price records found for nearby mandis. Refresh the cache or try another location.")
    best = items[0]
    direction = best["trend"]["direction"]
    if direction == "rising":
        signal = "Prices have been rising. Consider checking again in 2–3 days before deciding."
        signal_code = "rising"
    elif direction == "falling":
        signal = "Prices have been falling. Selling soon may be worth considering."
        signal_code = "falling"
    elif direction == "steady":
        signal = "Prices have been fairly steady. Compare today's net returns and your storage costs."
        signal_code = "steady"
    else:
        signal = "There is not enough recent price history for a trend signal."
        signal_code = "insufficient"
    return {
        "crop": CROPS[crop_id]["label"],
        "quantity": quantity,
        "quantity_unit": "quintals",
        "location": place_key,
        "transport_rate": transport_rate,
        "transport_rate_unit": "₹/km/quintal",
        "distance_method": "Estimated road distance (straight-line distance × 1.25)",
        "source": source,
        "data_as_of": max(item["price_date"] for item in items),
        "signal": {"code": signal_code, "text": signal, "market": best["mandi"]},
        "recommendations": items,
    }


@app.get("/api/universal-search")
def universal_search(q: str = Query(..., min_length=1, max_length=80), origin: str = Query("Medchal"), quantity: float = Query(20, gt=0, le=10000), transport_rate: float = Query(1.5, ge=0, le=100), origin_lat: float | None = Query(None, ge=-90, le=90), origin_lon: float | None = Query(None, ge=-180, le=180)) -> dict[str, Any]:
    """Search a crop/fruit/vegetable or a district/village/market in stored price records."""
    query = q.strip()
    folded = normalized_name(query)
    # Resolve Telangana district/mandal/village names independently of price records.
    # A place can exist in the LGD location directory even when no mandi price is published for it.
    location_matches = []
    if folded:
        for item in TELANGANA_VILLAGES:
            searchable = " ".join(str(item.get(k) or "") for k in ("district", "mandal", "village", "village_native", "pincode"))
            if folded in normalized_name(searchable):
                location_matches.append({
                    "district": item.get("district"), "mandal": item.get("mandal"),
                    "village": item.get("village"), "village_native": item.get("village_native"),
                    "village_code": item.get("village_code"), "pincode": item.get("pincode")
                })
                if len(location_matches) >= 100:
                    break
    crop_aliases = {
        "eggplant": "brinjal", "aubergine": "brinjal",
        "lady finger": "okra", "ladies finger": "okra", "bhindi": "okra",
        "bell pepper": "capsicum", "green peas": "peas",
        "sponge gourd": "ridge_gourd", "ash gourd": "bottle_gourd",
        "water melon": "watermelon", "sweet lime": "sweet_lime",
        "chikoo": "sapota", "sapota": "sapota",
        "green chili": "green_chilli", "green chilli": "green_chilli",
        "chilli": "green_chilli", "chili": "green_chilli",
        "lady s finger": "okra", "ladys finger": "okra", "ladies fingers": "okra"
    }
    crop_id = crop_aliases.get(folded)
    if not crop_id:
        crop_id = ALIASES.get(query.casefold())
    if not crop_id:
        crop_id = next((key for key, value in CROPS.items()
                        if normalized_name(value["label"]) == folded or key == folded.replace(" ", "_")), None)

    matched_location = next((name for name, value in LOCATIONS.items()
        if normalized_name(name) == folded or normalized_name(value["district"]) == folded), None)
    matched_market = next((name for name, value in MANDIS.items()
        if normalized_name(name) == folded or normalized_name(value["district"]) == folded), None)

    db = connect_db()
    # Resolve any commodity name present in the official feed, not just the bundled catalogue.
    if not crop_id:
        official_crop_keys = [r["crop"] for r in db.execute(
            "SELECT DISTINCT crop FROM prices WHERE source='data.gov.in' ORDER BY crop"
        ).fetchall()]
        exact_crop = next((key for key in official_crop_keys
                           if normalized_name(key.replace("_", " ")) == folded), None)
        if exact_crop is None:
            partial_crops = [key for key in official_crop_keys
                             if folded and folded in normalized_name(key.replace("_", " "))]
            if len(partial_crops) == 1:
                exact_crop = partial_crops[0]
        if exact_crop:
            crop_id = exact_crop
            CROPS.setdefault(crop_id, {"label": crop_id.replace("_", " ").title(), "api_name": crop_id})
    rows: list[dict[str, Any]] = []
    mode = "crop" if crop_id else "place"
    if crop_id:
        records = db.execute("""SELECT p.* FROM prices p JOIN (
            SELECT crop, mandi, MAX(price_date) AS latest FROM prices
            WHERE crop=? AND source='data.gov.in' GROUP BY crop, mandi
        ) x ON p.crop=x.crop AND p.mandi=x.mandi AND p.price_date=x.latest
        WHERE p.source='data.gov.in'
        ORDER BY p.state, p.district, p.mandi""", (crop_id,)).fetchall()
        title = f"{CROPS.get(crop_id, {'label': crop_id.replace('_', ' ').title()})['label']} — market-wise prices"
        description = "Available latest market prices, grouped by market centre and its recorded district."
    else:
        target_district = None
        if matched_location:
            target_district = LOCATIONS[matched_location]["district"]
        elif matched_market:
            target_district = MANDIS[matched_market]["district"]
        # A typed district returns all crop-market rows recorded for that district.
        if target_district:
            records = db.execute("""SELECT p.* FROM prices p JOIN (
                SELECT crop, mandi, MAX(price_date) AS latest FROM prices
                WHERE source='data.gov.in' GROUP BY crop, mandi
            ) x ON p.crop=x.crop AND p.mandi=x.mandi AND p.price_date=x.latest
            WHERE p.source='data.gov.in' AND lower(p.district)=lower(?) ORDER BY p.crop, p.mandi""", (target_district,)).fetchall()
            title = f"{target_district} — district market information"
            description = "Latest available crop prices for markets recorded in this district."
        elif matched_market:
            records = db.execute("""SELECT p.* FROM prices p JOIN (
                SELECT crop, MAX(price_date) AS latest FROM prices WHERE mandi=? AND source='data.gov.in' GROUP BY crop
            ) x ON p.crop=x.crop AND p.price_date=x.latest WHERE p.mandi=? AND p.source='data.gov.in' ORDER BY p.crop""", (matched_market, matched_market)).fetchall()
            title = f"{matched_market} — market information"
            description = f"Market records; district: {MANDIS[matched_market]['district']}."
        else:
            # Fallback: match a partial district or mandi name without guessing.
            like = f"%{query.casefold()}%"
            records = db.execute("""SELECT p.* FROM prices p JOIN (
                SELECT crop, mandi, MAX(price_date) AS latest FROM prices WHERE source='data.gov.in' GROUP BY crop, mandi
            ) x ON p.crop=x.crop AND p.mandi=x.mandi AND p.price_date=x.latest
            WHERE p.source='data.gov.in' AND (lower(p.district) LIKE ? OR lower(p.mandi) LIKE ?)
            ORDER BY p.state,p.district,p.mandi,p.crop""", (like, like)).fetchall()
            title = f"Search results for {query}"
            description = "Matching market and district records."
    db.close()
    origin_key = next((name for name in LOCATIONS if name.casefold() == origin.strip().casefold()), None)
    origin_point = LOCATIONS.get(origin_key) if origin_key else None
    for row in records:
        crop = CROPS.get(row["crop"], {"label": row["crop"]})
        market_point = MANDIS.get(row["mandi"])
        distance = None
        transport_qtl = None
        net_qtl = None
        transport_total = None
        net_total = None
        if market_point and ((origin_lat is not None and origin_lon is not None) or origin_point):
            start_lat = origin_lat if origin_lat is not None else origin_point["lat"]
            start_lon = origin_lon if origin_lon is not None else origin_point["lon"]
            distance = round(haversine_km(start_lat, start_lon, market_point["lat"], market_point["lon"]) * ROAD_DISTANCE_FACTOR)
            transport_qtl = round(distance * transport_rate, 2)
            net_qtl = round(float(row["modal_price"]) - transport_qtl, 2)
            transport_total = round(transport_qtl * quantity, 2)
            net_total = round(net_qtl * quantity, 2)
        rows.append({"crop": row["crop"], "crop_label": crop["label"], "market": row["mandi"],
            "district": row["district"], "state": row["state"], "min_price": row["min_price"],
            "max_price": row["max_price"], "modal_price": row["modal_price"],
            "price_date": row["price_date"], "source": row["source"], "distance_km": distance,
            "transport_per_quintal": transport_qtl, "estimated_net_per_quintal": net_qtl,
            "transport_total": transport_total, "estimated_net_total": net_total})
    return {"query": query, "mode": mode, "title": title, "description": description, "rows": rows,
            "location_matches": location_matches,
            "quantity_quintals": quantity, "origin": "device location" if origin_lat is not None and origin_lon is not None else origin_key, "transport_rate_per_km_quintal": transport_rate,
            "note": "Transport is an estimate from the selected origin. Labour, storage, packing, handling and mandi charges are not in the price dataset."}


@app.get("/api/telangana/district-villages")
def district_villages(district: str = Query(..., min_length=1, max_length=100)):
    matches = [v for v in TELANGANA_VILLAGES if normalized_name(v["district"]) == normalized_name(district)]
    if not matches: raise HTTPException(status_code=404, detail="District not found")
    return {"district": matches[0]["district"], "count": len(matches), "villages": sorted(matches, key=lambda v: (v["mandal"], v["village"]))}

@app.get("/api/telangana/village-detail")
def village_detail(code: int = Query(...)):
    village = next((v for v in TELANGANA_VILLAGES if int(v["village_code"]) == code), None)
    if village is None: raise HTTPException(status_code=404, detail="Village not found")
    db = connect_db()
    # First prefer an exact village-named mandi. If none exists, show the latest
    # fruit/vegetable prices from mandi markets in the same district, clearly
    # labelled as district-market reference prices (not village-specific prices).
    latest_sql = """SELECT p.* FROM prices p JOIN (
        SELECT crop, mandi, MAX(price_date) AS latest FROM prices
        WHERE lower(district)=lower(?) GROUP BY crop, mandi
    ) x ON p.crop=x.crop AND p.mandi=x.mandi AND p.price_date=x.latest
    WHERE lower(p.district)=lower(?) ORDER BY p.crop, p.mandi"""
    exact_rows = db.execute(latest_sql.replace("WHERE lower(p.district)=lower(?) ORDER BY p.crop, p.mandi", "WHERE lower(p.district)=lower(?) AND lower(p.mandi)=lower(?) ORDER BY p.crop, p.mandi"),
                            (village["district"], village["district"], village["village"])).fetchall()
    scope = "village_market"
    rows = exact_rows
    if not rows:
        rows = db.execute(latest_sql, (village["district"], village["district"])).fetchall()
        scope = "district_markets"
    db.close()
    produce_ids = {"banana", "mango", "potato", "brinjal", "cabbage", "cauliflower", "carrot", "okra", "cucumber", "bottle_gourd", "bitter_gourd", "ridge_gourd", "pumpkin", "beans", "peas", "capsicum", "garlic", "ginger", "apple", "grapes", "papaya", "guava", "orange", "tomato", "onion", "green_chilli", "lemon", "watermelon", "pomegranate", "pineapple", "coconut", "sweet_potato", "drumstick", "beetroot", "radish", "spinach"}
    prices = [{"crop": CROPS.get(r["crop"], {"label": r["crop"]})["label"], "market": r["mandi"], "district": r["district"], "minimum": r["min_price"], "maximum": r["max_price"], "modal": r["modal_price"], "date": r["price_date"], "source": r["source"]} for r in rows if r["crop"] in produce_ids]
    note = ("Prices are from this village's matching mandi record." if scope == "village_market" else
            "No mandi price record is named after this village. The prices below are the latest available fruit/vegetable prices from recorded mandi markets in the same district; they are district-market references, not guaranteed prices in this village.")
    return {"village": village, "prices": prices, "count": len(prices), "price_scope": scope, "note": note}

@app.get("/api/telangana/resolve")
def resolve_telangana_search(q: str = Query(..., min_length=1, max_length=100)) -> dict[str, Any]:
    """District input returns its village list; village input resolves directly to its detail page."""
    needle = normalized_name(q.strip())
    if not needle:
        raise HTTPException(status_code=422, detail="Enter a district or village name.")

    districts = {}
    for item in TELANGANA_VILLAGES:
        districts.setdefault(normalized_name(item["district"]), item["district"])
    district_name = districts.get(needle)
    if district_name:
        return {"type": "district", "district": district_name,
                "url": "/static/locations.html?district=" + urllib.parse.quote(district_name)}

    exact = [item for item in TELANGANA_VILLAGES
             if needle in {normalized_name(item.get("village", "")), normalized_name(item.get("village_native", ""))}]
    if len(exact) > 1:
        # If the village name also exactly matches its mandal (e.g. Kukatpally),
        # prefer that administrative match so a common search opens directly.
        same_mandal = [item for item in exact if normalized_name(item.get("mandal", "")) == needle]
        if len(same_mandal) == 1:
            exact = same_mandal
    if len(exact) == 1:
        item = exact[0]
        return {"type": "village", "village": item,
                "url": "/static/locations.html?code=" + str(item["village_code"])}
    if len(exact) > 1:
        return {"type": "multiple", "count": len(exact), "matches": exact[:100]}

    # A partial match is presented as suggestions; never silently open the wrong village.
    partial = [item for item in TELANGANA_VILLAGES
               if needle in normalized_name(" ".join(str(item.get(k) or "") for k in ("district", "mandal", "village", "village_native")))]
    return {"type": "suggestions", "count": len(partial), "matches": partial[:50]}
