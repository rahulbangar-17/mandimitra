"""Vercel serverless entry point for the MandiMitra FastAPI application."""
from backend.main import app

# Vercel's Python runtime detects the ASGI application named `app`.
