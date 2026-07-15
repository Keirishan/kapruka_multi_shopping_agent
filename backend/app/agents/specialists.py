import re
import time
from datetime import UTC, date, datetime, timedelta, timezone
from itertools import combinations
from typing import Any

from app.integrations.llm import LLMGateway
from app.integrations.mcp import MCPError, MCPGateway
from app.memory.state import ConciergeState
from app.schemas import AgentEvent, AgentStatus, Bundle, Language, Recipient

SRI_LANKA_TIMEZONE = timezone(timedelta(hours=5, minutes=30))
MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}
WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def _contains_range(text: str, start: int, end: int) -> bool:
    return any(start <= ord(char) <= end for char in text)


def extract_delivery_date(text: str, *, today: date | None = None) -> str | None:
    current = today or datetime.now(SRI_LANKA_TIMEZONE).date()
    lowered = text.lower()
    if "tomorrow" in lowered:
        return (current + timedelta(days=1)).isoformat()
    if re.search(r"\btoday\b", lowered):
        return current.isoformat()

    iso_match = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", lowered)
    if iso_match:
        try:
            return date(*(int(value) for value in iso_match.groups())).isoformat()
        except ValueError:
            return None

    day_month_match = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+"
        r"(january|february|march|april|may|june|july|august|september|october|"
        r"november|december)(?:\s+(20\d{2}))?\b",
        lowered,
    )
    month_day_match = re.search(
        r"\b(january|february|march|april|may|june|july|august|september|october|"
        r"november|december)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d{2}))?\b",
        lowered,
    )
    if day_month_match:
        day = int(day_month_match.group(1))
        month = MONTHS[day_month_match.group(2)]
        year_text = day_month_match.group(3)
    elif month_day_match:
        month = MONTHS[month_day_match.group(1)]
        day = int(month_day_match.group(2))
        year_text = month_day_match.group(3)
    else:
        day = month = 0
        year_text = None
    if day and month:
        year = int(year_text) if year_text else current.year
        try:
            parsed = date(year, month, day)
            if not year_text and parsed < current:
                parsed = date(year + 1, month, day)
            return parsed.isoformat()
        except ValueError:
            return None

    weekday_match = re.search(
        r"\b(?:(this\s+coming|next)\s+)?"
        r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        lowered,
    )
    if weekday_match:
        target = WEEKDAYS[weekday_match.group(2)]
        offset = (target - current.weekday()) % 7
        if offset == 0 and weekday_match.group(1):
            offset = 7
        return (current + timedelta(days=offset)).isoformat()
    return None


class BaseAgent:
    name = "Base Agent"
    label = "Base"

    @staticmethod
    def started() -> float:
        return time.perf_counter()

    def event(
        self,
        started: float,
        detail: str,
        status: AgentStatus = AgentStatus.COMPLETED,
        tool: str | None = None,
    ) -> list[AgentEvent]:
        return [
            AgentEvent(
                agent=self.name,
                label=self.label,
                status=status,
                detail=detail,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
                tool=tool,
                timestamp=datetime.now(UTC),
            )
        ]


class MultilingualUnderstandingAgent(BaseAgent):
    name = "multilingual_understanding"
    label = "Language Agent"

    _singlish = {
        "amma": "mother",
        "ekata": "for",
        "gift ekak": "a gift",
        "one": "needed",
        "yawanna": "send",
        "walata": "to",
        "wage": "around",
    }
    _thanglish_terms = {"enakku", "venum", "ku", "amma", "appa", "naalai"}

    def __init__(self, llm: LLMGateway | None = None) -> None:
        self.llm = llm

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        message = state["message"].strip()
        hint = state.get("language_hint", Language.AUTO)
        lowered = message.lower()
        if hint != Language.AUTO:
            language = hint
        elif _contains_range(message, 0x0D80, 0x0DFF):
            language = Language.SINHALA
        elif _contains_range(message, 0x0B80, 0x0BFF):
            language = Language.TAMIL
        elif any(term in lowered.split() for term in self._thanglish_terms):
            language = (
                Language.THANGLISH
                if "enakku" in lowered or "venum" in lowered
                else Language.SINGLISH
            )
        elif any(term in lowered for term in self._singlish):
            language = Language.SINGLISH
        else:
            language = Language.ENGLISH

        normalized = lowered
        for source, target in self._singlish.items():
            normalized = normalized.replace(source, target)
        normalized = normalized.replace("enakku", "i need").replace("venum", "needed")
        if self.llm:
            llm_result = await self.llm.normalize(message)
            if llm_result:
                language = llm_result.language
                normalized = llm_result.normalized_message.lower()
                normalized = normalized.replace("amma", "mother").replace("appa", "father")
        detail = f"Detected {language.value}; normalized request before orchestration."
        return {
            "language": language,
            "normalized_message": normalized,
            "agent_events": self.event(started, detail),
        }


class ShoppingOrchestratorAgent(BaseAgent):
    name = "shopping_orchestrator"
    label = "Orchestrator"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        tracking = bool(re.search(r"\b(track|tracking|order\s+(?:kp)?\d+)\b", text, re.I))
        workflow = "tracking" if tracking else "shopping"
        return {
            "workflow": workflow,
            "agent_events": self.event(
                started,
                f"Selected {workflow} workflow and activated only the required agents.",
            ),
        }


class IntentAgent(BaseAgent):
    name = "intent"
    label = "Intent Agent"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        if any(word in text for word in ("employees", "corporate", "staff", "clients")):
            intent, customer_type = "corporate_gifting", "corporate"
        elif any(word in text for word in ("gift", "birthday", "anniversary", "wedding", "mother")):
            intent, customer_type = "gift_purchase", "guest"
        elif "grocery" in text or "groceries" in text:
            intent, customer_type = "self_or_family_purchase", "guest"
        else:
            intent = state.get("intent", "shopping")
            customer_type = state.get("customer_type", "guest")
        return {
            "intent": intent,
            "customer_type": customer_type,
            "agent_events": self.event(started, f"Intent: {intent.replace('_', ' ')}."),
        }


class LifeEventAgent(BaseAgent):
    name = "life_event"
    label = "Life Event Agent"
    _events = (
        "birthday",
        "anniversary",
        "wedding",
        "housewarming",
        "new baby",
        "graduation",
    )

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        detected = next((event for event in self._events if event in text), None)
        occasion = detected or state.get("occasion")
        status = AgentStatus.COMPLETED if detected else AgentStatus.SKIPPED
        return {
            "occasion": occasion,
            "agent_events": self.event(
                started,
                (
                    f"Occasion detected: {occasion}."
                    if detected
                    else (
                        f"Preserved occasion: {occasion}."
                        if occasion
                        else "No explicit life event found."
                    )
                ),
                status,
            ),
        }


class CulturalIntelligenceAgent(BaseAgent):
    name = "cultural_intelligence"
    label = "Cultural Agent"
    _festivals = {
        "avurudu": "Sinhala and Tamil New Year",
        "new year": "Sinhala and Tamil New Year",
        "vesak": "Vesak",
        "deepavali": "Deepavali",
        "diwali": "Deepavali",
        "eid": "Eid",
        "christmas": "Christmas",
    }

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        detected = next((value for term, value in self._festivals.items() if term in text), None)
        context = detected or state.get("cultural_context")
        status = AgentStatus.COMPLETED if detected else AgentStatus.SKIPPED
        return {
            "cultural_context": context,
            "agent_events": self.event(
                started,
                (
                    f"Cultural context: {context}."
                    if detected
                    else (
                        f"Preserved cultural context: {context}."
                        if context
                        else "No festival context required."
                    )
                ),
                status,
            ),
        }


class RecipientAgent(BaseAgent):
    name = "recipient"
    label = "Recipient Agent"
    _relationships = {
        "grandmother": "grandmother",
        "grandma": "grandmother",
        "grandfather": "grandfather",
        "grandpa": "grandfather",
        "mother": "mother",
        "father": "father",
        "wife": "wife",
        "husband": "husband",
        "parents": "parents",
        "friend": "friend",
        "employees": "employees",
    }
    _locations = (
        "colombo",
        "kandy",
        "jaffna",
        "galle",
        "negombo",
        "kurunegala",
        "batticaloa",
        "matara",
    )

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        previous = state.get("recipient", Recipient())
        relationship = (
            next(
                (
                    normalized
                    for term, normalized in self._relationships.items()
                    if term in text
                ),
                None,
            )
            or previous.relationship
        )
        colombo_zone = re.search(r"\bcolombo\s*(0?[1-9]|1[0-5])\b", text)
        location = (
            f"Colombo {int(colombo_zone.group(1)):02d}"
            if colombo_zone
            else (
                next((value.title() for value in self._locations if value in text), None)
                or state.get("delivery_location")
                or previous.location
            )
        )
        quantity_match = re.search(r"\b(\d{1,4})\s+(?:employees|staff|clients|people)\b", text)
        quantity = int(quantity_match.group(1)) if quantity_match else previous.quantity
        recipient = previous.model_copy(
            update={
                "relationship": relationship,
                "location": location,
                "quantity": quantity,
            }
        )
        return {
            "recipient": recipient,
            "delivery_location": location,
            "agent_events": self.event(
                started,
                f"Recipient: {relationship or 'not specified'}"
                f"{f', {quantity} recipients' if quantity > 1 else ''}"
                f"{f' in {location}' if location else ''}.",
            ),
        }


class ShoppingStrategyAgent(BaseAgent):
    name = "shopping_strategy"
    label = "Strategy Agent"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        amount_match = re.search(
            r"(?:rs\.?|lkr|budget(?:\s+of)?|under|around)\s*([\d,]+)"
            r"|([\d,]+)\s*(?:rupees|wage)",
            text,
            re.I,
        )
        amount = (
            next((value for value in amount_match.groups() if value), None)
            if amount_match
            else None
        )
        budget = (
            float(amount.replace(",", ""))
            if amount
            else state.get("budget")
        )
        if "premium" in text or "luxury" in text:
            strategy = "premium"
        elif "today" in text or "tomorrow" in text:
            strategy = "fastest_delivery"
        else:
            strategy = "best_value"
        delivery_date = extract_delivery_date(text) or state.get("delivery_date")
        return {
            "budget": budget,
            "strategy": strategy,
            "delivery_date": delivery_date,
            "agent_events": self.event(
                started,
                f"Strategy: {strategy.replace('_', ' ')}"
                f"{f' within LKR {budget:,.0f}' if budget else ''}.",
            ),
        }


class ProductDiscoveryAgent(BaseAgent):
    name = "product_discovery"
    label = "Product Agent"

    def __init__(self, mcp: MCPGateway) -> None:
        self.mcp = mcp

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        text = state["normalized_message"]
        existing = state.get("recommendations", [])
        discovery_terms = (
            "gift",
            "birthday",
            "anniversary",
            "wedding",
            "grocery",
            "groceries",
            "flowers",
            "fruit",
            "oat",
            "healthy",
            "snack",
            "cake",
            "chocolate",
            "hamper",
            "employees",
            "corporate",
            "alternative",
            "another",
            "cheaper",
            "premium",
        )
        if existing and not any(term in text for term in discovery_terms):
            return {
                "recommendations": existing,
                "agent_events": self.event(
                    started,
                    f"Preserved {len(existing)} product choices while refining delivery details.",
                    AgentStatus.SKIPPED,
                ),
            }
        try:
            products = await self.mcp.search_products(
                query=state["normalized_message"],
                budget=state.get("budget"),
                location=state.get("delivery_location"),
            )
            return {
                "recommendations": products,
                "agent_events": self.event(
                    started,
                    f"MCP returned {len(products)} validated product candidates.",
                    tool="search_products",
                ),
            }
        except MCPError as exc:
            return {
                "recommendations": [],
                "errors": [{"code": exc.code, "message": str(exc)}],
                "agent_events": self.event(
                    started,
                    "Product search is unavailable; no unvalidated products were invented.",
                    AgentStatus.DEGRADED,
                    "search_products",
                ),
            }


class BundleBuilderAgent(BaseAgent):
    name = "bundle_builder"
    label = "Bundle Agent"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        products = state.get("recommendations", [])[:12]
        budget = state.get("budget")
        possible: list[tuple[float, tuple[Any, ...]]] = []
        for size in range(1, min(4, len(products)) + 1):
            for combo in combinations(products, size):
                total = sum(item.price for item in combo)
                if budget is None or total <= budget * 1.4:
                    possible.append((total, combo))
        possible.sort(key=lambda value: value[0])
        bundles: list[Bundle] = []
        if possible:
            picks = [
                ("Fastest Delivery", "fastest_delivery", possible[0]),
                (
                    "Best Value",
                    "best_value",
                    min(possible, key=lambda p: abs((budget or p[0]) - p[0])),
                ),
                ("Premium", "premium", possible[-1]),
            ]
            seen: set[tuple[str, ...]] = set()
            for name, strategy, (total, combo) in picks:
                ids = tuple(item.id for item in combo)
                if ids in seen:
                    continue
                seen.add(ids)
                bundles.append(
                    Bundle(
                        id=f"bundle-{strategy}",
                        name=name,
                        strategy=strategy,
                        product_ids=list(ids),
                        total=total,
                        savings=round(total * 0.04, 2) if len(combo) > 1 else 0,
                        delivery_label="MCP delivery validation next",
                        score=96 if strategy == state.get("strategy") else 87,
                    )
                )
        status = AgentStatus.COMPLETED if bundles else AgentStatus.SKIPPED
        return {
            "bundles": bundles,
            "agent_events": self.event(
                started,
                (
                    f"Built {len(bundles)} comparable bundles."
                    if bundles
                    else "No products to bundle."
                ),
                status,
            ),
        }


class BudgetOptimizationAgent(BaseAgent):
    name = "budget_optimization"
    label = "Budget Agent"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        budget = state.get("budget")
        bundles = state.get("bundles", [])
        if not budget:
            return {
                "agent_events": self.event(
                    started,
                    "No explicit budget; preserved value-ranked options.",
                    AgentStatus.SKIPPED,
                )
            }
        optimized = [bundle for bundle in bundles if bundle.total <= budget]
        if not optimized and bundles:
            optimized = [min(bundles, key=lambda bundle: bundle.total)]
        return {
            "bundles": optimized,
            "agent_events": self.event(
                started,
                f"{len(optimized)} bundle option(s) fit or best approach LKR {budget:,.0f}.",
            ),
        }


class DeliveryIntelligenceAgent(BaseAgent):
    name = "delivery_intelligence"
    label = "Delivery Agent"

    def __init__(self, mcp: MCPGateway) -> None:
        self.mcp = mcp

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        location = state.get("delivery_location")
        products = state.get("recommendations", [])
        if not location or not products:
            return {
                "delivery_quote": None,
                "agent_events": self.event(
                    started,
                    "Delivery quote needs a location and product selection.",
                    AgentStatus.SKIPPED,
                ),
            }
        ids = state.get("selected_product_ids") or [item.id for item in products[:3]]
        try:
            quote = await self.mcp.delivery_quote(ids, location, state.get("delivery_date"))
            bundles = [
                bundle.model_copy(update={"delivery_label": quote.estimated_date})
                for bundle in state.get("bundles", [])
            ]
            return {
                "delivery_quote": quote,
                "bundles": bundles,
                "agent_events": self.event(
                    started,
                    f"MCP validated {quote.estimated_date} delivery to {location}.",
                    tool="get_delivery_quote",
                ),
            }
        except MCPError as exc:
            return {
                "delivery_quote": None,
                "errors": [{"code": exc.code, "message": str(exc)}],
                "agent_events": self.event(
                    started,
                    "Recommendations remain visible; delivery is pending MCP validation.",
                    AgentStatus.DEGRADED,
                    "get_delivery_quote",
                ),
            }


class PersonalizationAgent(BaseAgent):
    name = "personalization"
    label = "Personalization Agent"

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        recipient = state.get("recipient", Recipient())
        occasion = state.get("occasion")
        if not recipient.relationship and not occasion:
            return {
                "agent_events": self.event(
                    started, "No personalization cues supplied.", AgentStatus.SKIPPED
                )
            }
        relation = recipient.relationship or "someone special"
        message = f"With love to my {relation}"
        if occasion:
            message += f" — wishing you a wonderful {occasion}!"
        return {
            "gift_message": message,
            "agent_events": self.event(started, "Prepared an editable, recipient-aware gift note."),
        }


class CheckoutAgent(BaseAgent):
    name = "checkout"
    label = "Checkout Agent"

    def __init__(self, mcp: MCPGateway) -> None:
        self.mcp = mcp

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        ids = state.get("selected_product_ids", [])
        location = state.get("delivery_location")
        if not ids or not location:
            return {
                "agent_events": self.event(
                    started, "Checkout awaits bundle and delivery address.", AgentStatus.SKIPPED
                )
            }
        try:
            result = await self.mcp.create_checkout(
                ids,
                state.get("recipient", Recipient()),
                location,
                state.get("gift_message"),
                state.get("delivery_date"),
            )
            return {
                "checkout": result,
                "agent_events": self.event(
                    started,
                    "MCP created guest checkout and click-to-pay link.",
                    tool="create_guest_checkout + generate_click_to_pay",
                ),
            }
        except MCPError as exc:
            return {
                "errors": [{"code": exc.code, "message": str(exc)}],
                "agent_events": self.event(
                    started, "Checkout could not be created.", AgentStatus.DEGRADED
                ),
            }


class OrderTrackingAgent(BaseAgent):
    name = "order_tracking"
    label = "Tracking Agent"

    def __init__(self, mcp: MCPGateway) -> None:
        self.mcp = mcp

    async def run(self, state: ConciergeState) -> dict[str, Any]:
        started = self.started()
        match = re.search(r"\b(?:KP)?\d{5,}\b", state["message"], re.I)
        order_id = match.group(0) if match else ""
        if not order_id:
            return {
                "agent_events": self.event(
                    started, "Please provide the Kapruka order number.", AgentStatus.SKIPPED
                )
            }
        try:
            tracking = await self.mcp.track_order(order_id)
            return {
                "tracking": tracking,
                "agent_events": self.event(
                    started,
                    f"MCP reports {tracking.status.replace('_', ' ')}.",
                    tool="track_order",
                ),
            }
        except MCPError as exc:
            return {
                "errors": [{"code": exc.code, "message": str(exc)}],
                "agent_events": self.event(
                    started, "Order tracking is temporarily unavailable.", AgentStatus.DEGRADED
                ),
            }
