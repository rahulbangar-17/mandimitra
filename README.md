# MandiMitra

Project structure: separate frontend and backend folders.

## Folder layout

- `frontend/` — HTML, CSS and JavaScript user interface.
- `backend/` — FastAPI application, requirements, environment example and bundled Telangana village directory data.

## Run locally (Windows PowerShell)

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

## Environment configuration

```powershell
Copy-Item .env.example .env
notepad .env
```

Add your `DATA_GOV_IN_API_KEY` if you have one. Keep `.env` private and do not commit it.

The backend serves the frontend from the `frontend/` folder at `/` and `/static/`.


## Search bar
The standalone village/district/produce search bar has been removed from the homepage. The harvest details form and its Compare Mandis action remain available.
