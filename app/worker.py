import logging
import os
import threading

from arq.connections import RedisSettings
from prometheus_client import start_http_server

from app.config import REDIS_DB, REDIS_HOST, REDIS_PORT
from app.db import init_db
from app.tasks import process_transaction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_METRICS_PORT = int(os.environ.get("METRICS_PORT", "9090"))


def _run_metrics_server() -> None:
    # prometheus_client default: blocking HTTP server; daemon thread keeps the arq process as single entrypoint.
    start_http_server(_METRICS_PORT)


async def startup(ctx: dict) -> None:
    await init_db()
    threading.Thread(target=_run_metrics_server, name="prometheus-metrics", daemon=True).start()
    logger.info("Worker DB ready; Prometheus metrics on :%s", _METRICS_PORT)


class WorkerSettings:
    redis_settings = RedisSettings(host=REDIS_HOST, port=REDIS_PORT, database=REDIS_DB)
    functions = [process_transaction]
    on_startup = startup
    max_tries = 50
    max_jobs = 50
