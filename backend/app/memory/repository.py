import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from typing import Protocol

from fastapi.encoders import jsonable_encoder
from sqlalchemy import case, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.memory.state import ConciergeState
from app.models.database import (
    AgentLog,
    Conversation,
    DeliveryQuoteRecord,
    RecommendationRecord,
    SessionRecord,
)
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


class SessionRepository(Protocol):
    async def get(self, session_id: str) -> ConciergeState | None: ...

    async def set(self, session_id: str, state: ConciergeState) -> None: ...

    async def save_turn(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
        state: ConciergeState,
    ) -> None: ...

    async def list_messages(self, session_id: str) -> list[dict[str, str]]: ...

    async def set_product_selected(
        self,
        session_id: str,
        product_id: str,
        selected: bool,
        product: Product | None = None,
    ) -> list[Product]: ...

    async def set_product_quantity(
        self,
        session_id: str,
        product_id: str,
        quantity: int,
    ) -> tuple[list[Product], dict[str, int]]: ...


class InMemorySessionRepository:
    def __init__(self) -> None:
        self._data: dict[str, ConciergeState] = {}
        self._messages: dict[str, list[dict[str, str]]] = {}
        self._lock = asyncio.Lock()

    async def get(self, session_id: str) -> ConciergeState | None:
        async with self._lock:
            state = self._data.get(session_id)
            return deepcopy(state) if state else None

    async def set(self, session_id: str, state: ConciergeState) -> None:
        async with self._lock:
            self._data[session_id] = deepcopy(state)

    async def save_turn(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
        state: ConciergeState,
    ) -> None:
        async with self._lock:
            messages = self._messages.setdefault(session_id, [])
            messages.extend(
                [
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": assistant_message},
                ]
            )

    async def list_messages(self, session_id: str) -> list[dict[str, str]]:
        async with self._lock:
            return deepcopy(self._messages.get(session_id, []))

    async def set_product_selected(
        self,
        session_id: str,
        product_id: str,
        selected: bool,
        product: Product | None = None,
    ) -> list[Product]:
        async with self._lock:
            state = self._data.get(session_id)
            if not state:
                raise KeyError(session_id)
            cart = {item.id: item for item in state.get("cart_items", [])}
            if selected:
                selected_product = product or next(
                    (
                        item
                        for item in state.get("recommendations", [])
                        if item.id == product_id
                    ),
                    None,
                )
                if not selected_product:
                    raise ValueError("Product snapshot is required.")
                cart[product_id] = selected_product
            else:
                cart.pop(product_id, None)
            state["cart_items"] = list(cart.values())
            state["selected_product_ids"] = list(cart)
            quantities = state.setdefault("cart_quantities", {})
            if selected:
                quantities.setdefault(product_id, 1)
            else:
                quantities.pop(product_id, None)
            return deepcopy(state["cart_items"])

    async def set_product_quantity(
        self,
        session_id: str,
        product_id: str,
        quantity: int,
    ) -> tuple[list[Product], dict[str, int]]:
        async with self._lock:
            state = self._data.get(session_id)
            if not state:
                raise KeyError(session_id)
            if product_id not in {item.id for item in state.get("cart_items", [])}:
                raise ValueError("Product is not in the cart.")
            quantities = state.setdefault("cart_quantities", {})
            quantities[product_id] = quantity
            return deepcopy(state["cart_items"]), deepcopy(quantities)


def _serialize_state(state: ConciergeState) -> dict:
    return jsonable_encoder(state)


def _restore_state(payload: dict) -> ConciergeState:
    state: ConciergeState = dict(payload)
    if language := state.get("language"):
        state["language"] = Language(language)
    if language_hint := state.get("language_hint"):
        state["language_hint"] = Language(language_hint)
    state["recipient"] = Recipient.model_validate(state.get("recipient") or {})
    state["recommendations"] = [
        Product.model_validate(product) for product in state.get("recommendations", [])
    ]
    state["cart_items"] = [
        Product.model_validate(product) for product in state.get("cart_items", [])
    ]
    state["bundles"] = [
        Bundle.model_validate(bundle) for bundle in state.get("bundles", [])
    ]
    if state.get("delivery_quote"):
        state["delivery_quote"] = DeliveryQuote.model_validate(state["delivery_quote"])
    if state.get("checkout"):
        state["checkout"] = CheckoutResult.model_validate(state["checkout"])
    if state.get("tracking"):
        state["tracking"] = TrackingResult.model_validate(state["tracking"])
    state["agent_events"] = [
        AgentEvent.model_validate(event) for event in state.get("agent_events", [])
    ]
    return state


class SQLAlchemySessionRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def get(self, session_id: str) -> ConciergeState | None:
        async with self._session_factory() as database:
            record = await database.get(SessionRecord, session_id)
            return _restore_state(record.context) if record else None

    async def set(self, session_id: str, state: ConciergeState) -> None:
        payload = _serialize_state(state)
        async with self._session_factory() as database:
            record = await database.get(SessionRecord, session_id)
            if record:
                record.language = str(state.get("language", Language.AUTO))
                record.context = payload
            else:
                database.add(
                    SessionRecord(
                        id=session_id,
                        language=str(state.get("language", Language.AUTO)),
                        context=payload,
                    )
                )
            await database.commit()

    async def save_turn(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
        state: ConciergeState,
    ) -> None:
        async with self._session_factory() as database:
            database.add_all(
                [
                    Conversation(
                        session_id=session_id,
                        role="user",
                        content=user_message,
                    ),
                    Conversation(
                        session_id=session_id,
                        role="assistant",
                        content=assistant_message,
                    ),
                ]
            )
            for product in state.get("recommendations", []):
                database.add(
                    RecommendationRecord(
                        session_id=session_id,
                        product_id=product.id,
                        reason=product.reason or "Recommended by the shopping concierge.",
                    )
                )
            if quote := state.get("delivery_quote"):
                database.add(
                    DeliveryQuoteRecord(
                        session_id=session_id,
                        district=quote.location,
                        delivery_cost=quote.cost,
                        quote_payload=jsonable_encoder(quote),
                    )
                )
            for event in state.get("agent_events", []):
                database.add(
                    AgentLog(
                        session_id=session_id,
                        correlation_id=state["correlation_id"],
                        agent=event.agent,
                        status=event.status.value,
                        duration_ms=event.duration_ms,
                        detail={
                            "label": event.label,
                            "detail": event.detail,
                            "tool": event.tool,
                        },
                    )
                )
            await database.commit()

    async def list_messages(self, session_id: str) -> list[dict[str, str]]:
        async with self._session_factory() as database:
            result = await database.execute(
                select(Conversation)
                .where(Conversation.session_id == session_id)
                .order_by(
                    Conversation.created_at,
                    case((Conversation.role == "user", 0), else_=1),
                    Conversation.id,
                )
            )
            return [
                {"role": item.role, "content": item.content}
                for item in result.scalars().all()
            ]

    async def set_product_selected(
        self,
        session_id: str,
        product_id: str,
        selected: bool,
        product: Product | None = None,
    ) -> list[Product]:
        async with self._session_factory() as database:
            record = await database.get(SessionRecord, session_id)
            if not record:
                raise KeyError(session_id)
            state = _restore_state(record.context)
            cart = {item.id: item for item in state.get("cart_items", [])}
            if selected:
                selected_product = product or next(
                    (
                        item
                        for item in state.get("recommendations", [])
                        if item.id == product_id
                    ),
                    None,
                )
                if not selected_product:
                    raise ValueError("Product snapshot is required.")
                cart[product_id] = selected_product
            else:
                cart.pop(product_id, None)
            state["cart_items"] = list(cart.values())
            state["selected_product_ids"] = list(cart)
            quantities = state.setdefault("cart_quantities", {})
            if selected:
                quantities.setdefault(product_id, 1)
            else:
                quantities.pop(product_id, None)
            record.context = _serialize_state(state)
            await database.execute(
                update(RecommendationRecord)
                .where(
                    RecommendationRecord.session_id == session_id,
                    RecommendationRecord.product_id == product_id,
                )
                .values(accepted_at=datetime.now(UTC).replace(tzinfo=None) if selected else None)
            )
            await database.commit()
            return state["cart_items"]

    async def set_product_quantity(
        self,
        session_id: str,
        product_id: str,
        quantity: int,
    ) -> tuple[list[Product], dict[str, int]]:
        async with self._session_factory() as database:
            record = await database.get(SessionRecord, session_id)
            if not record:
                raise KeyError(session_id)
            state = _restore_state(record.context)
            if product_id not in {item.id for item in state.get("cart_items", [])}:
                raise ValueError("Product is not in the cart.")
            quantities = state.setdefault("cart_quantities", {})
            quantities[product_id] = quantity
            record.context = _serialize_state(state)
            await database.commit()
            return state["cart_items"], quantities
