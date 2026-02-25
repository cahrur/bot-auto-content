"""
BotFB — FastAPI Application Entry Point.

Production-ready with CORS, rate limiting, structured logging, and health check.
"""

import secrets
import time
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.routers import auth, workspaces, facebook_pages, content_rules, drafts, schedules, logs
from app.routers import settings as settings_router
from app.routers import analytics
from app.routers import test_posting
from app.routers import debug as debug_router
from app.routers import public as public_router

settings = get_settings()

# ---- Structured Logging ----
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer() if settings.is_production else structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(20),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger()

# ---- Rate Limiter ----
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])


# ---- Lifespan ----
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    import asyncio
    from app.services.scheduler import insights_loop
    from app.tasks.autopilot_task import autopilot_loop
    from app.tasks.scheduler_task import scheduler_loop

    logger.info("botfb_starting", env=settings.APP_ENV)

    # Start background tasks
    # scheduler_loop: picks up overdue schedules, publishes (backup for Celery)
    # insights_loop: fetches FB post metrics every 6 hours
    # autopilot_loop: auto-generates AI content every 1 hour (if enabled)
    scheduler_bg = asyncio.create_task(scheduler_loop())
    insights_bg = asyncio.create_task(insights_loop())
    autopilot_bg = asyncio.create_task(autopilot_loop())

    yield

    # Cancel background tasks on shutdown
    for task in [scheduler_bg, insights_bg, autopilot_bg]:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    logger.info("botfb_shutting_down")


# ---- App Instance ----
app = FastAPI(
    title=settings.APP_NAME,
    description="Bot AI Auto Content & Auto Post/Schedule for Facebook Pages",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# ---- Middleware: CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# ---- Middleware: Rate Limiting ----
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---- Middleware: Strip Trailing Slash (all methods) ----
@app.middleware("http")
async def strip_trailing_slash(request: Request, call_next):
    """Strip trailing slashes for all methods. Required because Coolify proxy
    adds trailing slashes, and SPA catch-all prevents FastAPI redirect_slashes."""
    path = request.scope.get("path", "")
    if path != "/" and path.endswith("/"):
        request.scope["path"] = path.rstrip("/")
    return await call_next(request)


# ---- Middleware: Request ID + Logging ----
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    """Add request ID, log requests, measure latency."""
    request_id = request.headers.get("X-Request-ID", secrets.token_hex(8))
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)

    start_time = time.perf_counter()

    logger.info(
        "request_started",
        method=request.method,
        path=request.url.path,
        client=request.client.host if request.client else "unknown",
    )

    response: Response = await call_next(request)

    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
    response.headers["X-Request-ID"] = request_id

    logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        latency_ms=latency_ms,
    )

    return response


# ---- Include Routers ----
API_V1 = "/api/v1"

app.include_router(auth.router, prefix=f"{API_V1}/auth", tags=["Auth"])
app.include_router(workspaces.router, prefix=f"{API_V1}/workspaces", tags=["Workspaces"])
app.include_router(facebook_pages.router, prefix=f"{API_V1}/facebook", tags=["Facebook Pages"])
app.include_router(content_rules.router, prefix=f"{API_V1}/content-rules", tags=["Content Rules"])
app.include_router(drafts.router, prefix=f"{API_V1}/drafts", tags=["Drafts"])
app.include_router(schedules.router, prefix=f"{API_V1}/schedules", tags=["Schedules"])
app.include_router(logs.router, prefix=f"{API_V1}/logs", tags=["Logs"])
app.include_router(settings_router.router, prefix=f"{API_V1}/settings", tags=["Settings"])
app.include_router(analytics.router, prefix=f"{API_V1}/analytics", tags=["Analytics"])
app.include_router(test_posting.router, prefix=f"{API_V1}/facebook", tags=["Test Posting"])
app.include_router(debug_router.router, prefix=f"{API_V1}/debug", tags=["Debug"])
app.include_router(public_router.router, tags=["Public"])

# ---- Health Check ----
@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint for Docker/load balancer probes."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
    }


# ---- Serve React SPA in production ----
import os
from pathlib import Path
from starlette.staticfiles import StaticFiles
from starlette.responses import FileResponse, JSONResponse

STATIC_DIR = Path("/app/static")

logger_main = structlog.get_logger()

# Mount /assets if exists (Vite build output)
_assets_dir = STATIC_DIR / "assets"
if _assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")
    logger_main.info("spa_assets_mounted", path=str(_assets_dir))
else:
    logger_main.warning("spa_assets_not_found", path=str(_assets_dir))


# Catch-all: serve index.html for SPA routing (MUST be last route)
@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    """Serve React SPA for all non-API routes. Never serve HTML for /api/* paths."""
    # API routes should never return HTML — return proper 404
    if full_path.startswith("api/"):
        return JSONResponse({"detail": "Not Found"}, status_code=404)

    index_file = STATIC_DIR / "index.html"

    if not index_file.exists():
        return JSONResponse(
            {"detail": "Frontend not built. Static dir: " + str(STATIC_DIR), "exists": STATIC_DIR.exists()},
            status_code=404,
        )

    # Check if it's a specific static file
    file_path = STATIC_DIR / full_path
    if full_path and file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path))

    # SPA fallback
    return FileResponse(str(index_file))
