from datetime import date

import pytest

from app.agents import RecipientAgent
from app.agents.specialists import extract_delivery_date
from app.integrations.mcp import DemoKaprukaMCPGateway, LiveKaprukaMCPGateway
from app.memory.repository import InMemorySessionRepository
from app.schemas import ChatRequest, Language, Recipient
from app.services.concierge import ConciergeService


@pytest.fixture
def service() -> ConciergeService:
    return ConciergeService(DemoKaprukaMCPGateway(), InMemorySessionRepository())


@pytest.mark.asyncio
async def test_singlish_birthday_flow_runs_multi_agent_graph(service: ConciergeService) -> None:
    response = await service.converse(
        ChatRequest(
            session_id="birthday",
            message="Amma birthday ekata Rs. 20,000 wage gift ekak Colombo walata yawanna one.",
        ),
        "corr-1",
    )

    assert response.context.language == Language.SINGLISH
    assert response.context.recipient.relationship == "mother"
    assert response.context.occasion == "birthday"
    assert response.context.budget == 20_000
    assert response.context.delivery_location == "Colombo"
    assert response.recommendations
    assert response.bundles
    assert response.delivery_quote
    assert response.delivery_quote.available
    labels = {event.label for event in response.agent_events}
    assert {
        "Language Agent",
        "Orchestrator",
        "Intent Agent",
        "Life Event Agent",
        "Recipient Agent",
        "Product Agent",
        "Delivery Agent",
    } <= labels


@pytest.mark.asyncio
async def test_corporate_new_year_flow_extracts_quantity(service: ConciergeService) -> None:
    response = await service.converse(
        ChatRequest(
            session_id="corporate",
            message="We need New Year gifts for 50 employees.",
        ),
        "corr-2",
    )
    assert response.context.customer_type == "corporate"
    assert response.context.recipient.quantity == 50
    assert response.context.cultural_context == "Sinhala and Tamil New Year"
    assert any(product.category == "hampers" for product in response.recommendations)


@pytest.mark.asyncio
async def test_tracking_uses_short_dynamic_route(service: ConciergeService) -> None:
    response = await service.converse(
        ChatRequest(session_id="track", message="Track order KP123456."),
        "corr-3",
    )
    assert response.tracking
    assert response.tracking.order_id == "KP123456"
    assert response.tracking.status == "out_for_delivery"
    labels = [event.label for event in response.agent_events]
    assert "Tracking Agent" in labels
    assert "Product Agent" not in labels


@pytest.mark.asyncio
async def test_demo_mcp_checkout_and_delivery() -> None:
    mcp = DemoKaprukaMCPGateway()
    quote = await mcp.delivery_quote(["KAP-CAKE-101"], "Jaffna", "Tomorrow")
    assert quote.available
    assert quote.cost == 1250

    checkout = await mcp.create_checkout(
        ["KAP-CAKE-101"],
        Recipient(relationship="mother"),
        "Colombo 07",
        "Happy birthday!",
    )
    assert checkout.checkout_id.startswith("KPC-")
    assert str(checkout.payment_url).startswith("https://")


@pytest.mark.asyncio
async def test_recipient_agent_preserves_colombo_delivery_zone() -> None:
    result = await RecipientAgent().run(
        {"normalized_message": "send a birthday gift to mother in colombo 3"}
    )
    assert result["delivery_location"] == "Colombo 03"


def test_explicit_and_relative_delivery_dates_are_parsed() -> None:
    today = date(2026, 6, 28)
    assert (
        extract_delivery_date(
            "Delivery Town: Colombo 04 Delivery Date: 1st July 2026",
            today=today,
        )
        == "2026-07-01"
    )
    assert (
        extract_delivery_date("this coming Wednesday", today=today)
        == "2026-07-01"
    )


def test_birthday_search_keeps_recipient_context() -> None:
    assert (
        LiveKaprukaMCPGateway._shopping_query(
            "Suggest a birthday gift for my grandmother"
        )
        == "birthday gifts for grandmother"
    )
    assert (
        LiveKaprukaMCPGateway._shopping_query("Birthday present for my father")
        == "birthday gifts for father"
    )
    assert LiveKaprukaMCPGateway._shopping_query("Show me fruits") == "fruits"
    assert LiveKaprukaMCPGateway._shopping_query("Show me oats") == "oats"


@pytest.mark.asyncio
async def test_cart_persists_across_gifts_fruits_and_oats() -> None:
    sessions = InMemorySessionRepository()
    concierge = ConciergeService(DemoKaprukaMCPGateway(), sessions)

    gifts = await concierge.converse(
        ChatRequest(session_id="multi-category", message="Show me gift items"),
        "corr-cart-1",
    )
    gift = gifts.recommendations[0]
    await sessions.set_product_selected(
        "multi-category",
        gift.id,
        True,
        gift,
    )

    fruits = await concierge.converse(
        ChatRequest(session_id="multi-category", message="Show me fruits"),
        "corr-cart-2",
    )
    assert fruits.recommendations
    assert all(item.category == "fruits" for item in fruits.recommendations)
    assert gift.id in fruits.context.selected_product_ids
    fruit = fruits.recommendations[0]
    await sessions.set_product_selected(
        "multi-category",
        fruit.id,
        True,
        fruit,
    )

    oats = await concierge.converse(
        ChatRequest(session_id="multi-category", message="Show me oats items"),
        "corr-cart-3",
    )
    assert oats.recommendations
    assert all(item.category == "oats" for item in oats.recommendations)
    assert {gift.id, fruit.id} <= set(oats.context.selected_product_ids)
    assert {item.id for item in oats.context.cart_items} == {gift.id, fruit.id}
    assert oats.checkout is None


@pytest.mark.asyncio
async def test_cart_quantities_are_persisted_and_bounded_by_schema() -> None:
    sessions = InMemorySessionRepository()
    concierge = ConciergeService(DemoKaprukaMCPGateway(), sessions)
    response = await concierge.converse(
        ChatRequest(session_id="quantity-cart", message="Show me gift items"),
        "corr-quantity-1",
    )
    product = response.recommendations[0]
    await sessions.set_product_selected(
        "quantity-cart",
        product.id,
        True,
        product,
    )

    items, quantities = await sessions.set_product_quantity(
        "quantity-cart",
        product.id,
        3,
    )

    assert [item.id for item in items] == [product.id]
    assert quantities == {product.id: 3}
    state = await sessions.get("quantity-cart")
    assert state
    assert state["cart_quantities"][product.id] == 3


@pytest.mark.asyncio
async def test_exact_july_first_follow_up_is_used_for_delivery(
    service: ConciergeService,
) -> None:
    await service.converse(
        ChatRequest(
            session_id="explicit-date",
            message="Suggest a birthday gift for my grandma.",
        ),
        "corr-date-1",
    )
    response = await service.converse(
        ChatRequest(
            session_id="explicit-date",
            message="Delivery Town: Colombo 04 Delivery Date: 1st July 2026",
        ),
        "corr-date-2",
    )

    assert response.context.delivery_date == "2026-07-01"
    assert response.context.recipient.relationship == "grandmother"
    assert response.delivery_quote
    assert response.delivery_quote.estimated_date == "2026-07-01"
    assert "enter the recipient's name, phone number" in response.response.lower()
