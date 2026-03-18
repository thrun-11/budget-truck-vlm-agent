from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from app.routes import search

app = FastAPI(title="Budget Truck VLM Agent")

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="templates")

# Include routes
app.include_router(search.router)


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")
