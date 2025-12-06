from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

router = APIRouter()

# Get the backend directory (parent of api directory)
backend_dir = Path(__file__).parent.parent
templates_dir = backend_dir / "templates"
templates = Jinja2Templates(directory=str(templates_dir))


@router.get("/dealhub", response_class=HTMLResponse)
async def dealhub_ui(request: Request):
    """DealHub UI page showing listings and negotiations"""
    return templates.TemplateResponse("mini_ebay.html", {"request": request})

