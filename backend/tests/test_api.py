from collections.abc import AsyncIterator

import pytest
from fastapi import HTTPException

from app.api.routes import checkout
from app.integrations.mcp import DemoKaprukaMCPGateway
from app.memory.repository import InMemorySessionRepository
from app.schemas import CheckoutRequest, Product, Recipient


@pytest.fixture
def checkout_payload() -> CheckoutRequest:
    return CheckoutRequest(
        session_id="checkout-session",
        idempotency_key="checkout-key-123",
        product_ids=["KAP-1"],
        recipient=Recipient(name="Nadeesha", phone="+94771234567"),
        delivery_address="10 Main Street, Colombo 04",
        delivery_date="2026-07-16",
    )


@pytest.fixture
async def sessions() -> AsyncIterator[InMemorySessionRepository]:
    repository = InMemorySessionRepository()
    await repository.set(
        "checkout-session",
        {
            "recommendations": [
                Product(
                    id="KAP-1",
                    name="Birthday Cake",
                    category="cakes",
                    price=6500,
                )
            ],
            "cart_items": [],
        },
    )
    yield repository


@pytest.mark.asyncio
async def test_checkout_requires_an_existing_session(
    checkout_payload: CheckoutRequest,
) -> None:
    with pytest.raises(HTTPException) as exc:
        await checkout(
            checkout_payload.model_copy(update={"session_id": "missing-session"}),
            DemoKaprukaMCPGateway(),
            InMemorySessionRepository(),
        )
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_checkout_rejects_unvalidated_product_ids(
    checkout_payload: CheckoutRequest,
    sessions: InMemorySessionRepository,
) -> None:
    with pytest.raises(HTTPException) as exc:
        await checkout(
            checkout_payload.model_copy(update={"product_ids": ["UNKNOWN"]}),
            DemoKaprukaMCPGateway(),
            sessions,
        )
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_checkout_reuses_result_for_an_identical_request(
    checkout_payload: CheckoutRequest,
    sessions: InMemorySessionRepository,
) -> None:
    gateway = DemoKaprukaMCPGateway()
    first = await checkout(checkout_payload, gateway, sessions)
    second = await checkout(checkout_payload, gateway, sessions)
    assert second.checkout_id == first.checkout_id

