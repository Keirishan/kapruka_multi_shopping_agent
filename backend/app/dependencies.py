from functools import lru_cache

from app.config import get_settings
from app.database import get_session_factory
from app.integrations.cache import CachedMCPGateway
from app.integrations.llm import LLMGateway
from app.integrations.mcp import MCPGateway, build_mcp_gateway
from app.memory.repository import SessionRepository, SQLAlchemySessionRepository
from app.services.concierge import ConciergeService


@lru_cache
def get_mcp_gateway() -> MCPGateway:
    settings = get_settings()
    gateway = build_mcp_gateway(settings)
    if settings.mcp_cache_enabled:
        return CachedMCPGateway(
            gateway,
            settings.redis_url,
            settings.product_cache_ttl_seconds,
        )
    return gateway


@lru_cache
def get_session_repository() -> SessionRepository:
    return SQLAlchemySessionRepository(get_session_factory())


@lru_cache
def get_llm_gateway() -> LLMGateway:
    return LLMGateway(get_settings())


@lru_cache
def get_concierge_service() -> ConciergeService:
    return ConciergeService(
        get_mcp_gateway(),
        get_session_repository(),
        get_llm_gateway(),
    )
