from contextlib import asynccontextmanager
from pathlib import Path

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import REDIS_DB, REDIS_HOST, REDIS_PORT
from app.db import init_db
from app.routers import events, misc, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.arq_pool = await create_pool(
        RedisSettings(host=REDIS_HOST, port=REDIS_PORT, database=REDIS_DB)
    )
    yield
    await app.state.arq_pool.close()


app = FastAPI(title="Transaction Event Service", version="0.1.0", lifespan=lifespan)

_static = Path(__file__).resolve().parent / "static"
if _static.is_dir():
    app.mount("/ui", StaticFiles(directory=str(_static), html=True), name="ui")

app.include_router(events.router)
app.include_router(users.router)
app.include_router(misc.router)
