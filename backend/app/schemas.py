from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
)

SessionId = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$",
    ),
]


class Language(StrEnum):
    AUTO = "auto"
    ENGLISH = "english"
    SINHALA = "sinhala"
    TAMIL = "tamil"
    SINGLISH = "singlish"
    THANGLISH = "thanglish"


class AgentStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    DEGRADED = "degraded"


class Recipient(BaseModel):
    relationship: str | None = Field(default=None, max_length=60)
    name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, min_length=9, max_length=24)
    location: str | None = Field(default=None, max_length=120)
    preferences: list[str] = Field(default_factory=list, max_length=50)
    quantity: int = Field(default=1, ge=1, le=10_000)


class Product(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=120)
    price: float = Field(ge=0)
    currency: str = "LKR"
    image_url: HttpUrl | None = None
    available: bool = True
    delivery_tags: list[str] = Field(default_factory=list)
    reason: str = ""
    confidence: int = Field(default=80, ge=0, le=100)


class Bundle(BaseModel):
    id: str
    name: str
    strategy: str
    product_ids: list[str]
    total: float = Field(ge=0)
    currency: str = "LKR"
    savings: float = Field(default=0, ge=0)
    delivery_label: str = "Delivery validation required"
    score: int = Field(default=80, ge=0, le=100)


class DeliveryQuote(BaseModel):
    available: bool
    location: str
    estimated_date: str
    cost: float = Field(ge=0)
    currency: str = "LKR"
    confidence: int = Field(ge=0, le=100)
    message: str = ""


class CheckoutResult(BaseModel):
    checkout_id: str
    payment_url: HttpUrl
    expires_at: datetime | None = None
    status: str = "created"


class TrackingEvent(BaseModel):
    status: str
    label: str
    occurred_at: datetime | None = None
    completed: bool = False


class TrackingResult(BaseModel):
    order_id: str
    status: str
    eta: str | None = None
    location: str | None = None
    timeline: list[TrackingEvent] = Field(default_factory=list)


class AgentEvent(BaseModel):
    agent: str
    label: str
    status: AgentStatus
    detail: str
    duration_ms: float = Field(default=0, ge=0)
    tool: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ShoppingContext(BaseModel):
    session_id: SessionId
    language: Language = Language.AUTO
    normalized_message: str = ""
    customer_type: str = "guest"
    intent: str = "shopping"
    recipient: Recipient = Field(default_factory=Recipient)
    occasion: str | None = None
    cultural_context: str | None = None
    budget: float | None = Field(default=None, ge=0)
    delivery_location: str | None = None
    delivery_date: str | None = None
    strategy: str = "best_value"
    selected_product_ids: list[str] = Field(default_factory=list)
    cart_items: list[Product] = Field(default_factory=list)
    cart_quantities: dict[str, int] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    session_id: SessionId
    message: str = Field(min_length=1, max_length=2_000)
    language: Language = Language.AUTO

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        return " ".join(value.replace("\x00", "").split())


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    context: ShoppingContext
    recommendations: list[Product] = Field(default_factory=list)
    bundles: list[Bundle] = Field(default_factory=list)
    delivery_quote: DeliveryQuote | None = None
    checkout: CheckoutResult | None = None
    tracking: TrackingResult | None = None
    agent_events: list[AgentEvent] = Field(default_factory=list)
    correlation_id: str


class RecommendationRequest(ChatRequest):
    budget: float | None = Field(default=None, ge=0)
    location: str | None = Field(default=None, max_length=120)


class DeliveryQuoteRequest(BaseModel):
    session_id: SessionId
    location: str = Field(min_length=2, max_length=120)
    product_ids: list[str] = Field(min_length=1, max_length=50)
    requested_date: str | None = None


class CheckoutRequest(BaseModel):
    session_id: SessionId
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=100)
    product_ids: list[str] = Field(min_length=1, max_length=50)
    recipient: Recipient
    delivery_address: str = Field(min_length=5, max_length=500)
    delivery_date: str | None = Field(default=None, max_length=20)
    gift_message: str | None = Field(default=None, max_length=500)


class ConversationMessage(BaseModel):
    role: str
    content: str


class SessionHistoryResponse(BaseModel):
    session_id: SessionId
    messages: list[ConversationMessage] = Field(default_factory=list)


class ProductSelectionRequest(BaseModel):
    product_id: str = Field(min_length=1, max_length=100)
    selected: bool = True
    product: Product | None = None


class ProductSelectionResponse(BaseModel):
    session_id: SessionId
    selected_product_ids: list[str] = Field(default_factory=list)
    cart_items: list[Product] = Field(default_factory=list)
    quantities: dict[str, int] = Field(default_factory=dict)
    total: float = Field(default=0, ge=0)


class CartResponse(BaseModel):
    session_id: SessionId
    items: list[Product] = Field(default_factory=list)
    quantities: dict[str, int] = Field(default_factory=dict)
    total: float = Field(default=0, ge=0)


class CartQuantityRequest(BaseModel):
    quantity: int = Field(ge=1, le=99)


class ErrorResponse(BaseModel):
    success: bool = False
    error_code: str
    message: str
    correlation_id: str
    details: Any | None = None
