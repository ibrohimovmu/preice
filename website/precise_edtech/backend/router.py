import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

# Absolute path to the frontend directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__line__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

try:
    from .main import app
except ImportError:
    # If starting directly, we can define a quick router
    app = FastAPI(title="Precise Ed-Tech (Local Dev)")

# Mount static files (css, js, images) if needed
# app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    path = os.path.join(FRONTEND_DIR, "index.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/{page}.html", response_class=HTMLResponse)
async def serve_pages(page: str):
    path = os.path.join(FRONTEND_DIR, f"{page}.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "Page not found", 404
