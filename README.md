# MandiMitra

MandiMitra is a FastAPI application with a browser frontend for mandi-price comparisons and transport-adjusted market recommendations.

## Deploying the combined app to Vercel

This project uses Vercel's native Python framework detection. The root `index.py` exports the FastAPI application and the root `requirements.txt` declares its dependencies.

1. Set the Vercel project **Root Directory** to the folder containing `index.py`, `requirements.txt`, `backend/`, and `frontend/`.
2. Use the **Other** framework preset or allow Vercel to detect the Python app. Do not set a custom Build Command or Output Directory.
3. Set Python version to 3.12 if the dashboard asks; `.python-version` also pins it.
4. Remove any old `MANDIMITRA_DB_PATH` environment variable from Vercel. The code now forces SQLite to `/tmp/mandimitra.sqlite3` on Vercel.
5. Redeploy with **Clear build cache** enabled.
6. Test `https://YOUR-DOMAIN/api/health` and then the frontend at `https://YOUR-DOMAIN/`.

## Important database limitation

Vercel's `/tmp` directory is writable but temporary and local to a function instance. SQLite data can be lost when an instance is replaced and may not be shared between instances. This deployment is suitable for a demo/test. For durable production price history, connect a managed database (for example PostgreSQL or Vercel Postgres) and migrate the SQLite operations.

## Local development

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn index:app --reload --port 8000
```

Open `http://127.0.0.1:8000/`. Health check: `http://127.0.0.1:8000/api/health`.
