# MandiMitra

MandiMitra compares Telangana mandi prices after estimated transport costs. The project is split into `backend/` and `frontend/` so you can open the project root in VS Code and run each part in a separate terminal.

## Run both parts in VS Code

Open the extracted project folder in VS Code. Start the backend in the first terminal, from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r backend\requirements.txt
py -m uvicorn backend.main:app --reload
```

In a second terminal, also from the project root, start the frontend:

```powershell
py -m http.server 5500 --directory frontend
```

Open <http://127.0.0.1:5500> in your browser. The frontend calls the backend at <http://127.0.0.1:8000>. The backend allows local development origins for this setup.

You can also open <http://127.0.0.1:8000> to have FastAPI serve the frontend directly. The API documentation is at <http://127.0.0.1:8000/docs> and the health check is at <http://127.0.0.1:8000/api/health>.

## Project layout

```text
MandiMitra/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html
│   └── script.js
└── README.md
```

The frontend uses plain HTML, CSS and JavaScript, with no frontend build step or external libraries. It compares tomato, paddy, chilli, cotton and maize for origins Hyderabad, Medchal, Warangal and Nizamabad. Transport rate is in rupees per kilometre per quintal.

## Optional live prices

The app works with clearly labelled illustrative prices by default. To try data.gov.in, copy `backend/.env.example` to `backend/.env`, then set `DATA_GOV_API_KEY` and `DATA_GOV_RESOURCE_ID`. Keep the key in the backend environment; never put it in frontend code.

The Open Government Data mandi dataset publishes daily minimum, maximum and modal prices. The backend reads the modal price and only accepts configured markets. The listed data.gov.in resource may require the API to be requested or enabled for your account. Until it is available, the SQLite demo cache remains in use.

## Estimate limits

Market routes and demo prices are prototypes. Road distances are approximate. The estimate excludes fees, loading, quality grades and negotiation. Add accurate road distances/geocoding and real price history before using the estimate as a farmer's expected sale proceeds.
