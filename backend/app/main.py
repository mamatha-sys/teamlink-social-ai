import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.accounts.routes import router as accounts_router
from app.brands.routes import router as brands_router
from app.campaigns.routes import router as campaigns_router
from app.connections.routes import router as connections_router
from app.connections.store import keep_fresh
from app.core.config import get_settings
from app.core.db import get_engine
from app.core.redis import get_redis
from app.identity.routes import router as auth_router
from app.insights.routes import router as insights_router
from app.media.routes import router as media_router
from app.posts.routes import router as posts_router
from app.publishing.routes import router as publishing_router
from app.registry import check_configuration
from app.system.routes import router as system_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Web addresses can carry secrets, so requests are not logged.
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    check_configuration()
    saved_keys = asyncio.create_task(keep_fresh())
    yield
    saved_keys.cancel()
    await get_engine().dispose()
    await get_redis().aclose()


_local = get_settings().app_env == "local"
app = FastAPI(
    title="Teamlink Social AI",
    lifespan=lifespan,
    docs_url="/docs" if _local else None,
    redoc_url=None,
    openapi_url="/openapi.json" if _local else None,
)


@app.exception_handler(RequestValidationError)
async def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    """Names the bad fields without repeating their values, which can be passwords."""
    detail = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in error.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


app.include_router(system_router)
app.include_router(auth_router)
app.include_router(brands_router)
app.include_router(campaigns_router)
app.include_router(posts_router)
app.include_router(media_router)
app.include_router(accounts_router)
app.include_router(publishing_router)
app.include_router(insights_router)
app.include_router(connections_router)
