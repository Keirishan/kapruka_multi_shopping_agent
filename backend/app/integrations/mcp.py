import asyncio
import json
import re
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import httpx
from pydantic import ValidationError

from app.config import Settings
from app.observability import logger
from app.schemas import (
    CheckoutResult,
    DeliveryQuote,
    Product,
    Recipient,
    TrackingEvent,
    TrackingResult,
)


class MCPError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


class MCPGateway(ABC):
    async def aclose(self) -> None:
        """Release resources held by the gateway, if any."""
        return None

    @abstractmethod
    async def search_products(
        self, query: str, budget: float | None, location: str | None
    ) -> list[Product]: ...

    @abstractmethod
    async def browse_categories(self) -> list[str]: ...

    @abstractmethod
    async def delivery_quote(
        self, product_ids: list[str], location: str, requested_date: str | None
    ) -> DeliveryQuote: ...

    @abstractmethod
    async def create_checkout(
        self,
        product_ids: list[str],
        recipient: Recipient,
        delivery_address: str,
        gift_message: str | None,
        requested_date: str | None = None,
    ) -> CheckoutResult: ...

    @abstractmethod
    async def track_order(self, order_id: str) -> TrackingResult: ...


class LiveKaprukaMCPGateway(MCPGateway):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        endpoint = str(settings.kapruka_mcp_url).rstrip("/")
        self.endpoint = endpoint if endpoint.endswith("/mcp") else f"{endpoint}/mcp"
        self.protocol_version = "2025-06-18"
        self.session_id: str | None = None
        self._session_lock = asyncio.Lock()
        headers = {
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": self.protocol_version,
        }
        if settings.kapruka_mcp_token:
            headers["Authorization"] = (
                f"Bearer {settings.kapruka_mcp_token.get_secret_value()}"
            )
        self.client = httpx.AsyncClient(
            headers=headers,
            timeout=settings.mcp_timeout_seconds,
        )

    async def aclose(self) -> None:
        await self.client.aclose()

    async def _post(self, **kwargs: Any) -> httpx.Response:
        """POST with bounded retries for transient transport and 5xx failures."""
        for attempt in range(self.settings.mcp_max_retries + 1):
            try:
                response = await self.client.post(self.endpoint, **kwargs)
                response.raise_for_status()
                return response
            except httpx.TimeoutException as exc:
                code = "MCP_TIMEOUT"
                message = "Kapruka MCP request timed out."
                retryable = True
                last_error: Exception = exc
            except httpx.HTTPStatusError as exc:
                code = "MCP_UNAVAILABLE"
                message = f"Kapruka MCP returned HTTP {exc.response.status_code}."
                retryable = exc.response.status_code >= 500
                last_error = exc
            except httpx.RequestError as exc:
                code = "MCP_UNAVAILABLE"
                message = "Kapruka MCP could not be reached."
                retryable = True
                last_error = exc

            if not retryable or attempt >= self.settings.mcp_max_retries:
                raise MCPError(code, message) from last_error
            await asyncio.sleep(min(0.25 * (2**attempt), 2.0))
        raise MCPError("MCP_UNAVAILABLE", "Kapruka MCP could not be reached.")

    @staticmethod
    def _decode_response(response: httpx.Response) -> dict[str, Any]:
        content_type = response.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            for line in response.text.splitlines():
                if line.startswith("data:"):
                    return json.loads(line.removeprefix("data:").strip())
            raise json.JSONDecodeError("No MCP data event", response.text, 0)
        return response.json()

    def _session_headers(self) -> dict[str, str]:
        return {"Mcp-Session-Id": self.session_id} if self.session_id else {}

    async def _ensure_session(self) -> None:
        if self.session_id:
            return
        async with self._session_lock:
            if self.session_id:
                return
            response = await self._post(
                json={
                    "jsonrpc": "2.0",
                    "id": str(uuid.uuid4()),
                    "method": "initialize",
                    "params": {
                        "protocolVersion": self.protocol_version,
                        "capabilities": {},
                        "clientInfo": {
                            "name": "kapruka-ai-shopping-concierge",
                            "version": "0.1.0",
                        },
                    },
                },
            )
            payload = self._decode_response(response)
            if payload.get("error"):
                raise MCPError("MCP_INITIALIZATION_FAILED", str(payload["error"]))
            self.session_id = response.headers.get("mcp-session-id")
            if not self.session_id:
                raise MCPError("MCP_INITIALIZATION_FAILED", "MCP session ID was not returned.")
            await self._post(
                headers=self._session_headers(),
                json={
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized",
                    "params": {},
                },
            )

    async def _call(self, tool: str, arguments: dict[str, Any]) -> Any:
        await self._ensure_session()
        request_id = str(uuid.uuid4())
        started = datetime.now(UTC)
        try:
            response = await self._post(
                headers=self._session_headers(),
                json={
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": "tools/call",
                    "params": {"name": tool, "arguments": arguments},
                },
            )
            payload = self._decode_response(response)
        except json.JSONDecodeError as exc:
            raise MCPError("MCP_UNAVAILABLE", f"Kapruka MCP request failed: {exc}") from exc
        finally:
            elapsed = (datetime.now(UTC) - started).total_seconds() * 1000
            logger.info("mcp_call", tool=tool, latency_ms=round(elapsed, 2))

        if payload.get("error"):
            raise MCPError("MCP_TOOL_ERROR", str(payload["error"].get("message", "Tool failed")))
        result = payload.get("result", {})
        if isinstance(result, dict) and result.get("isError"):
            content = result.get("content", [])
            message = (
                content[0].get("text", "Kapruka MCP tool failed.")
                if content
                else "Tool failed."
            )
            raise MCPError("MCP_TOOL_ERROR", message)
        structured = result.get("structuredContent") if isinstance(result, dict) else None
        if isinstance(structured, dict) and isinstance(structured.get("result"), str):
            return self._parse_tool_text(structured["result"])
        content = result.get("content") if isinstance(result, dict) else None
        if isinstance(content, list) and content:
            text = content[0].get("text")
            if isinstance(text, str):
                return self._parse_tool_text(text)
        return result

    @staticmethod
    def _parse_tool_text(text: str) -> Any:
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            if text.lower().startswith("error"):
                raise MCPError("MCP_TOOL_ERROR", text) from exc
            return {"message": text}

    @staticmethod
    def _shopping_query(query: str) -> str:
        lowered = query.lower()
        mappings = (
            (("birthday", "grandmother"), "birthday gifts for grandmother"),
            (("birthday", "grandma"), "birthday gifts for grandmother"),
            (("birthday", "grandfather"), "birthday gifts for grandfather"),
            (("birthday", "grandpa"), "birthday gifts for grandfather"),
            (("birthday", "mother"), "birthday gifts for mother"),
            (("birthday", "father"), "birthday gifts for father"),
            (("birthday", "wife"), "birthday gifts for wife"),
            (("birthday", "husband"), "birthday gifts for husband"),
            (("birthday", "friend"), "birthday gifts for friend"),
            (("birthday",), "birthday gifts"),
            (("new year", "employee"), "new year gift hamper"),
            (("avurudu",), "avurudu gift hamper"),
            (("grocery",), "grocery essentials"),
            (("wedding",), "wedding gifts"),
            (("anniversary",), "anniversary gifts"),
            (("fruit",), "fruits"),
            (("oat",), "oats"),
            (("flower",), "flowers"),
            (("cake",), "cakes"),
        )
        for required, replacement in mappings:
            if all(term in lowered for term in required):
                return replacement
        cleaned = re.sub(r"\b(?:rs|lkr)\.?\s*[\d,]+", " ", lowered)
        cleaned = re.sub(r"[^a-z0-9 ]+", " ", cleaned)
        return " ".join(cleaned.split())[:200] or "gift"

    async def search_products(
        self, query: str, budget: float | None, location: str | None
    ) -> list[Product]:
        raw = await self._call(
            self.settings.mcp_tool_search_products,
            {
                "params": {
                    "q": self._shopping_query(query),
                    "max_price": budget,
                    "in_stock_only": True,
                    "limit": self.settings.mcp_product_search_limit,
                    "currency": "LKR",
                    "response_format": "json",
                }
            },
        )
        items = raw.get("results", []) if isinstance(raw, dict) else []
        products: list[Product] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            price = item.get("price") or {}
            amount = price.get("amount")
            if amount is None:
                continue
            category = item.get("category") or {}
            category_name = (
                category.get("name", "Other") if isinstance(category, dict) else str(category)
            )
            products.append(
                Product(
                    id=str(item.get("id", "")),
                    name=str(item.get("name", "Kapruka product")),
                    category=category_name,
                    price=float(amount),
                    currency=str(price.get("currency", "LKR")),
                    image_url=item.get("image_url") or None,
                    available=bool(item.get("in_stock", False)),
                    delivery_tags=(
                        ["international"] if item.get("ships_internationally") else ["sri-lanka"]
                    ),
                    reason=(
                        f"Live Kapruka match for {category_name}"
                        + (f", selected for delivery to {location}" if location else "")
                    ),
                    confidence=92,
                )
            )
        if not products:
            raise MCPError("MCP_EMPTY_RESULTS", "Kapruka returned no purchasable products.")
        return products

    async def browse_categories(self) -> list[str]:
        raw = await self._call(
            self.settings.mcp_tool_browse_categories,
            {"params": {"depth": 1, "response_format": "json"}},
        )
        values = raw.get("categories", []) if isinstance(raw, dict) else []
        names = [
            str(item["name"])
            for item in values
            if isinstance(item, dict) and item.get("name")
        ]
        if not names:
            raise MCPError("MCP_INVALID_RESPONSE", "Invalid category response from MCP.")
        return names

    @staticmethod
    def _delivery_date(requested_date: str | None) -> str:
        sri_lanka = timezone(timedelta(hours=5, minutes=30))
        today = datetime.now(sri_lanka).date()
        if not requested_date:
            return today.isoformat()
        lowered = requested_date.lower()
        if lowered == "today":
            return today.isoformat()
        if lowered == "tomorrow":
            return (today + timedelta(days=1)).isoformat()
        try:
            return datetime.fromisoformat(requested_date).date().isoformat()
        except ValueError as exc:
            raise MCPError(
                "INVALID_DELIVERY_DATE",
                f"Unsupported delivery date: {requested_date}.",
            ) from exc

    async def delivery_quote(
        self, product_ids: list[str], location: str, requested_date: str | None
    ) -> DeliveryQuote:
        normalized_requested_date = self._delivery_date(requested_date)
        raw = await self._call(
            self.settings.mcp_tool_delivery_quote,
            {
                "params": {
                    "city": location,
                    "delivery_date": normalized_requested_date,
                    "product_id": product_ids[0] if product_ids else None,
                    "response_format": "json",
                }
            },
        )
        try:
            available = bool(raw["available"])
            estimated = (
                raw.get("checked_date")
                if available
                else raw.get("next_available_date") or raw.get("checked_date")
            )
            estimated_date = str(estimated or normalized_requested_date)
            if available and estimated_date != normalized_requested_date:
                raise MCPError(
                    "MCP_DATE_MISMATCH",
                    "Kapruka validated a different date than the one requested.",
                )
            if not available and estimated_date < normalized_requested_date:
                raise MCPError(
                    "MCP_DATE_MISMATCH",
                    "Kapruka returned an alternative date before the requested date.",
                )
            return DeliveryQuote(
                available=available,
                location=str(raw.get("city", location)),
                estimated_date=estimated_date,
                cost=float(raw.get("rate", 0)),
                currency=str(raw.get("currency", "LKR")),
                confidence=98 if available else 65,
                message=str(
                    raw.get("perishable_warning")
                    or raw.get("reason")
                    or "Validated by Kapruka MCP."
                ),
            )
        except ValidationError as exc:
            raise MCPError("MCP_INVALID_RESPONSE", "Invalid delivery response from MCP.") from exc
        except (KeyError, TypeError, ValueError) as exc:
            raise MCPError("MCP_INVALID_RESPONSE", "Invalid delivery response from MCP.") from exc

    async def create_checkout(
        self,
        product_ids: list[str],
        recipient: Recipient,
        delivery_address: str,
        gift_message: str | None,
        requested_date: str | None = None,
    ) -> CheckoutResult:
        if not recipient.phone:
            raise MCPError(
                "MISSING_CHECKOUT_DETAILS",
                "Recipient phone number is required for live Kapruka checkout.",
            )
        recipient_name = recipient.name or recipient.relationship or "Recipient"
        city = recipient.location or delivery_address
        order = await self._call(
            self.settings.mcp_tool_guest_checkout,
            {
                "params": {
                    "cart": [{"product_id": item, "quantity": 1} for item in product_ids],
                    "recipient": {"name": recipient_name, "phone": recipient.phone},
                    "delivery": {
                        "address": delivery_address,
                        "city": city,
                        "location_type": "house",
                        "date": self._delivery_date(requested_date or "tomorrow"),
                    },
                    "sender": {"name": "Guest Shopper", "anonymous": False},
                    "gift_message": gift_message,
                    "currency": "LKR",
                    "response_format": "json",
                }
            },
        )
        try:
            return CheckoutResult(
                checkout_id=str(order["order_ref"]),
                payment_url=str(order["checkout_url"]),
                expires_at=order.get("expires_at"),
                status="created",
            )
        except (KeyError, TypeError, ValidationError) as exc:
            raise MCPError("MCP_INVALID_RESPONSE", "Invalid checkout response from MCP.") from exc

    async def track_order(self, order_id: str) -> TrackingResult:
        raw = await self._call(
            self.settings.mcp_tool_track_order,
            {"params": {"order_number": order_id, "response_format": "json"}},
        )
        try:
            recipient = raw.get("recipient") or {}
            progress = raw.get("progress") or []
            timeline = [
                TrackingEvent(
                    status=str(item.get("step", "update")).lower().replace(" ", "_"),
                    label=str(item.get("step", "Order update")),
                    occurred_at=None,
                    completed=True,
                )
                for item in progress
                if isinstance(item, dict)
            ]
            return TrackingResult(
                order_id=str(raw.get("order_number", order_id)),
                status=str(raw.get("status", "unknown")),
                eta=raw.get("delivery_date"),
                location=recipient.get("city") if isinstance(recipient, dict) else None,
                timeline=timeline,
            )
        except (TypeError, ValidationError) as exc:
            raise MCPError("MCP_INVALID_RESPONSE", "Invalid tracking response from MCP.") from exc


class DemoKaprukaMCPGateway(MCPGateway):
    """Deterministic challenge demo adapter with the same contracts as live MCP."""

    _catalog = [
        Product(
            id="KAP-CAKE-101",
            name="Celebration Chocolate Ribbon Cake",
            category="cakes",
            price=6_500,
            delivery_tags=["same-day", "colombo", "kandy"],
        ),
        Product(
            id="KAP-FLOWER-204",
            name="Pink Rose & Lily Bouquet",
            category="flowers",
            price=5_200,
            delivery_tags=["same-day", "colombo", "kandy", "jaffna"],
        ),
        Product(
            id="KAP-CHOCO-309",
            name="Ceylon Artisan Chocolate Box",
            category="chocolates",
            price=3_400,
            delivery_tags=["islandwide"],
        ),
        Product(
            id="KAP-CARD-022",
            name="Personalized Birthday Greeting Card",
            category="personalized",
            price=1_100,
            delivery_tags=["islandwide"],
        ),
        Product(
            id="KAP-HAMPER-502",
            name="Avurudu Heritage Gift Hamper",
            category="hampers",
            price=8_900,
            delivery_tags=["islandwide", "corporate"],
        ),
        Product(
            id="KAP-GROCERY-410",
            name="Family Essentials Grocery Box",
            category="groceries",
            price=7_750,
            delivery_tags=["next-day", "islandwide"],
        ),
        Product(
            id="KAP-SPA-118",
            name="Ayurvedic Wellness Gift Set",
            category="wellness",
            price=9_800,
            delivery_tags=["islandwide"],
        ),
        Product(
            id="KAP-FRUIT-601",
            name="Seasonal Fresh Fruit Basket",
            category="fruits",
            price=6_200,
            delivery_tags=["next-day", "colombo", "kandy"],
        ),
        Product(
            id="KAP-OATS-701",
            name="Healthy Wholegrain Oats Pack",
            category="oats",
            price=2_450,
            delivery_tags=["islandwide"],
        ),
    ]

    async def search_products(
        self, query: str, budget: float | None, location: str | None
    ) -> list[Product]:
        lowered = query.lower()
        keywords = {
            "grocery": {"groceries"},
            "parents": {"groceries", "wellness"},
            "birthday": {"cakes", "flowers", "chocolates", "personalized"},
            "amma": {"cakes", "flowers", "chocolates", "wellness"},
            "mother": {"cakes", "flowers", "chocolates", "wellness"},
            "fruit": {"fruits"},
            "oat": {"oats"},
            "new year": {"hampers"},
            "avurudu": {"hampers"},
            "corporate": {"hampers"},
            "employee": {"hampers"},
        }
        categories: set[str] = set()
        for term, values in keywords.items():
            if term in lowered:
                categories.update(values)
        candidates = [
            item.model_copy(deep=True)
            for item in self._catalog
            if not categories or item.category in categories
        ]
        if budget:
            candidates = [item for item in candidates if item.price <= budget]
        if not candidates:
            candidates = [item.model_copy(deep=True) for item in self._catalog[:4]]
        for item in candidates:
            item.reason = (
                f"Fits your {item.category} need and is available through Kapruka"
                + (f" for {location}" if location else "")
            )
            item.confidence = 94 if item.category in categories else 82
        return candidates[:6]

    async def browse_categories(self) -> list[str]:
        return sorted({item.category for item in self._catalog})

    async def delivery_quote(
        self, product_ids: list[str], location: str, requested_date: str | None
    ) -> DeliveryQuote:
        normalized = location.strip().title()
        remote = normalized.lower() in {"jaffna", "batticaloa", "trincomalee"}
        return DeliveryQuote(
            available=True,
            location=normalized,
            estimated_date=requested_date or ("Tomorrow" if not remote else "Within 2 days"),
            cost=1_250 if remote else 650,
            confidence=88 if remote else 98,
            message="Validated against the Kapruka demo MCP delivery capability.",
        )

    async def create_checkout(
        self,
        product_ids: list[str],
        recipient: Recipient,
        delivery_address: str,
        gift_message: str | None,
        requested_date: str | None = None,
    ) -> CheckoutResult:
        checkout_id = f"KPC-{uuid.uuid4().hex[:8].upper()}"
        return CheckoutResult(
            checkout_id=checkout_id,
            payment_url=f"https://pay.example.kapruka.lk/{checkout_id}",
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )

    async def track_order(self, order_id: str) -> TrackingResult:
        now = datetime.now(UTC)
        return TrackingResult(
            order_id=order_id.upper(),
            status="out_for_delivery",
            eta="Today, 4:30 PM",
            location="Colombo delivery hub",
            timeline=[
                TrackingEvent(
                    status="created",
                    label="Order created",
                    occurred_at=now - timedelta(days=1, hours=4),
                    completed=True,
                ),
                TrackingEvent(
                    status="confirmed",
                    label="Order confirmed",
                    occurred_at=now - timedelta(days=1, hours=3),
                    completed=True,
                ),
                TrackingEvent(
                    status="preparing",
                    label="Preparing",
                    occurred_at=now - timedelta(hours=5),
                    completed=True,
                ),
                TrackingEvent(
                    status="out_for_delivery",
                    label="Out for delivery",
                    occurred_at=now - timedelta(hours=1),
                    completed=True,
                ),
                TrackingEvent(status="delivered", label="Delivered", completed=False),
            ],
        )


def build_mcp_gateway(settings: Settings) -> MCPGateway:
    if settings.mcp_demo_mode:
        return DemoKaprukaMCPGateway()
    return LiveKaprukaMCPGateway(settings)
