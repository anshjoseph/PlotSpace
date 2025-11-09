"""
implement static route for html file

Endpoints:
    GET /ui,
"""
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from plot_space.config import get_config, Config


_router = APIRouter(
    prefix="/ui",
    tags=["ui"]
)

def get_ui_router():
    return _router


@_router.get("/")
async def load_page():
    config = get_config()
    html = ""
    with open(config.html_src, 'r') as file:
        html = file.read()
    return HTMLResponse(
        content=html
    )

