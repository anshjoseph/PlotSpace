from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from plot_space.config import get_config


_router = APIRouter(
    prefix="/ui",
    tags=["UI"]
)

def get_ui_router():
    return _router


@_router.get("/", response_class=HTMLResponse)
async def load_page():
    config = get_config()

    with open(config.html_src, "r", encoding="utf-8") as file:
        html_content = file.read()

    return HTMLResponse(html_content)
