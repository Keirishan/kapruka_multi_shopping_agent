import operator
from typing import Annotated, Any, TypedDict

from app.schemas import (
    AgentEvent,
    Bundle,
    CheckoutResult,
    DeliveryQuote,
    Language,
    Product,
    Recipient,
    TrackingResult,
)


class ConciergeState(TypedDict, total=False):
    session_id: str
    conversation_id: str
    correlation_id: str
    message: str
    language_hint: Language
    language: Language
    normalized_message: str
    workflow: str
    customer_type: str
    intent: str
    recipient: Recipient
    occasion: str | None
    cultural_context: str | None
    budget: float | None
    delivery_location: str | None
    delivery_date: str | None
    strategy: str
    selected_product_ids: list[str]
    cart_items: list[Product]
    cart_quantities: dict[str, int]
    recommendations: list[Product]
    bundles: list[Bundle]
    delivery_quote: DeliveryQuote | None
    gift_message: str | None
    checkout: CheckoutResult | None
    checkout_fingerprint: str
    checkout_idempotency_key: str
    tracking: TrackingResult | None
    response: str
    agent_events: Annotated[list[AgentEvent], operator.add]
    errors: Annotated[list[dict[str, Any]], operator.add]
