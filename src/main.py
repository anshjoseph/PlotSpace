from plot_space.config import get_config
from plot_space.utils import configure_logger
from plot_space.controller import (
    get_analysis_agent_router,
    get_ui_router
)

from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn


logger = configure_logger(__file__)

@asynccontextmanager
async def lifespan(app:FastAPI):
    get_config()
    logger.info("config loaded")
    logger.info("application started")
    yield
    logger.info("application stoped")


app = FastAPI(
    lifespan=lifespan
)
app.include_router(get_analysis_agent_router())
app.include_router(get_ui_router())

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9781
    )