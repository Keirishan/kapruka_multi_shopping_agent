from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import get_settings
from app.database import database_ready, get_engine, initialize_database
from app.dependencies import get_mcp_gateway
from app.middleware import (
    RateLimitMiddleware,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
)
from app.observability import configure_logging, logger

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.app_env in {"development", "test"}:
        await initialize_database()
    logger.info("application_started", environment=settings.app_env)
    try:
        yield
    finally:
        if get_mcp_gateway.cache_info().currsize:
            await get_mcp_gateway().aclose()
        await get_engine().dispose()
        logger.info("application_stopped")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Multilingual multi-agent shopping concierge powered by Kapruka MCP.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, settings=settings)
app.add_middleware(SecurityHeadersMiddleware, settings=settings)
app.add_middleware(RequestContextMiddleware)
app.include_router(router, prefix=settings.api_prefix)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "kapruka-concierge-api"}


@app.get("/health/live")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
async def readiness() -> JSONResponse:
    database_ok = await database_ready()
    return JSONResponse(
        status_code=200 if database_ok else 503,
        content={
            "status": "ready" if database_ok else "not_ready",
            "checks": {"database": "ok" if database_ok else "unavailable"},
        },
    )


def _error_payload(request: Request, code: str, message: str, details=None) -> dict:
    return {
        "success": False,
        "error_code": code,
        "message": message,
        "correlation_id": getattr(request.state, "correlation_id", ""),
        "details": details,
    }


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error_payload(request, "VALIDATION_ERROR", "Invalid request.", exc.errors()),
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(
            request,
            detail.get("error_code", "HTTP_ERROR"),
            detail.get("message", str(exc.detail)),
        ),
    )


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error", error=str(exc))
    return JSONResponse(
        status_code=500,
        content=_error_payload(request, "INTERNAL_ERROR", "An unexpected error occurred."),
    )
