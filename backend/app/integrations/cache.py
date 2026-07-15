import hashlib
import json

from redis.asyncio import Redis

from app.integrations.mcp import MCPGateway
from app.observability import logger
from app.schemas import CheckoutResult, DeliveryQuote, Product, Recipient, TrackingResult


class CachedMCPGateway(MCPGateway):
    """Short-lived cache for read-only MCP discovery operations.

    Delivery, checkout, and tracking always go directly to Kapruka because
    those operations are time-sensitive or state-changing.
    """

    def __init__(self, inner: MCPGateway, redis_url: str, ttl_seconds: int) -> None:
        self.inner = inner
        self.ttl_seconds = ttl_seconds
        self.redis = Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=0.25,
            socket_timeout=0.25,
        )

    async def aclose(self) -> None:
        await self.redis.aclose()
        await self.inner.aclose()

    @staticmethod
    def _key(namespace: str, payload: dict) -> str:
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        return f"kapruka:{namespace}:{digest}"

    async def search_products(
        self,
        query: str,
        budget: float | None,
        location: str | None,
    ) -> list[Product]:
        key = self._key(
            "products",
            {"query": query.casefold().strip(), "budget": budget, "location": location},
        )
        try:
            cached = await self.redis.get(key)
            if cached:
                logger.info("product_cache_hit", cache_key=key)
                return [
                    Product.model_validate(item)
                    for item in json.loads(cached)
                ]
        except Exception as exc:
            logger.warning("product_cache_read_failed", error=str(exc))

        products = await self.inner.search_products(query, budget, location)
        try:
            await self.redis.setex(
                key,
                self.ttl_seconds,
                json.dumps(
                    [item.model_dump(mode="json") for item in products],
                    separators=(",", ":"),
                ),
            )
        except Exception as exc:
            logger.warning("product_cache_write_failed", error=str(exc))
        return products

    async def browse_categories(self) -> list[str]:
        key = "kapruka:categories"
        try:
            cached = await self.redis.get(key)
            if cached:
                return list(json.loads(cached))
        except Exception as exc:
            logger.warning("category_cache_read_failed", error=str(exc))
        categories = await self.inner.browse_categories()
        try:
            await self.redis.setex(key, self.ttl_seconds * 5, json.dumps(categories))
        except Exception as exc:
            logger.warning("category_cache_write_failed", error=str(exc))
        return categories

    async def delivery_quote(
        self,
        product_ids: list[str],
        location: str,
        requested_date: str | None,
    ) -> DeliveryQuote:
        return await self.inner.delivery_quote(product_ids, location, requested_date)

    async def create_checkout(
        self,
        product_ids: list[str],
        recipient: Recipient,
        delivery_address: str,
        gift_message: str | None,
        requested_date: str | None = None,
    ) -> CheckoutResult:
        return await self.inner.create_checkout(
            product_ids,
            recipient,
            delivery_address,
            gift_message,
            requested_date,
        )

    async def track_order(self, order_id: str) -> TrackingResult:
        return await self.inner.track_order(order_id)
