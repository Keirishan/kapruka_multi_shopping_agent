import hashlib
import json
from collections import Counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.dependencies import (
    get_concierge_service,
    get_mcp_gateway,
    get_session_repository,
)
from app.integrations.mcp import MCPError, MCPGateway
from app.memory.repository import SessionRepository
from app.schemas import (
    CartQuantityRequest,
    CartResponse,
    ChatRequest,
    ChatResponse,
    CheckoutRequest,
    CheckoutResult,
    DeliveryQuote,
    DeliveryQuoteRequest,
    ProductSelectionRequest,
    ProductSelectionResponse,
    RecommendationRequest,
    SessionHistoryResponse,
    SessionId,
    ShoppingContext,
    TrackingResult,
)
from app.security import validate_user_message
from app.services.concierge import ConciergeService

router = APIRouter()


def correlation_id(request: Request) -> str:
    return request.state.correlation_id


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    request: Request,
    service: Annotated[ConciergeService, Depends(get_concierge_service)],
) -> ChatResponse:
    validate_user_message(payload.message)
    return await service.converse(payload, correlation_id(request))


@router.post("/recommendations", response_model=ChatResponse)
async def recommendations(
    payload: RecommendationRequest,
    request: Request,
    service: Annotated[ConciergeService, Depends(get_concierge_service)],
) -> ChatResponse:
    validate_user_message(payload.message)
    return await service.converse(
        payload,
        correlation_id(request),
        budget=payload.budget,
        location=payload.location,
    )


@router.post("/delivery/quote", response_model=DeliveryQuote)
async def delivery_quote(
    payload: DeliveryQuoteRequest,
    mcp: Annotated[MCPGateway, Depends(get_mcp_gateway)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> DeliveryQuote:
    try:
        quote = await mcp.delivery_quote(
            payload.product_ids, payload.location, payload.requested_date
        )
        state = await sessions.get(payload.session_id)
        if state:
            state["delivery_location"] = payload.location
            state["delivery_date"] = payload.requested_date
            state["delivery_quote"] = quote
            await sessions.set(payload.session_id, state)
        return quote
    except MCPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": exc.code, "message": str(exc)},
        ) from exc


@router.post("/checkout", response_model=CheckoutResult)
async def checkout(
    payload: CheckoutRequest,
    mcp: Annotated[MCPGateway, Depends(get_mcp_gateway)],
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> CheckoutResult:
    request_data = payload.model_dump(
        mode="json",
        exclude={"idempotency_key"},
    )
    fingerprint = hashlib.sha256(
        json.dumps(request_data, sort_keys=True).encode("utf-8")
    ).hexdigest()
    state = await sessions.get(payload.session_id)
    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "SESSION_NOT_FOUND", "message": "Session not found."},
        )
    allowed_product_ids = {
        item.id
        for item in [*state.get("recommendations", []), *state.get("cart_items", [])]
    }
    unknown_product_ids = set(Counter(payload.product_ids)) - allowed_product_ids
    if unknown_product_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": "INVALID_CART",
                "message": "Checkout contains products that were not validated for this session.",
            },
        )
    previous_key = state.get("checkout_idempotency_key")
    if (
        payload.idempotency_key
        and previous_key == payload.idempotency_key
        and state.get("checkout_fingerprint") != fingerprint
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error_code": "IDEMPOTENCY_CONFLICT",
                "message": "This checkout key was already used for different cart details.",
            },
        )
    if state.get("checkout") and state.get("checkout_fingerprint") == fingerprint:
        return state["checkout"]
    try:
        result = await mcp.create_checkout(
            payload.product_ids,
            payload.recipient,
            payload.delivery_address,
            payload.gift_message,
            payload.delivery_date,
        )
        state["checkout"] = result
        state["checkout_fingerprint"] = fingerprint
        state["checkout_idempotency_key"] = payload.idempotency_key or fingerprint
        await sessions.set(payload.session_id, state)
        return result
    except MCPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": exc.code, "message": str(exc)},
        ) from exc


@router.get("/orders/{order_id}", response_model=TrackingResult)
async def track_order(
    order_id: str,
    mcp: Annotated[MCPGateway, Depends(get_mcp_gateway)],
) -> TrackingResult:
    if len(order_id) > 50:
        raise HTTPException(status_code=400, detail="Invalid order identifier.")
    try:
        return await mcp.track_order(order_id)
    except MCPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": exc.code, "message": str(exc)},
        ) from exc


@router.get("/sessions/{session_id}", response_model=ShoppingContext)
async def session_context(
    session_id: SessionId,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> ShoppingContext:
    state = await sessions.get(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found.")
    return ShoppingContext(
        session_id=session_id,
        language=state.get("language", "auto"),
        normalized_message=state.get("normalized_message", ""),
        customer_type=state.get("customer_type", "guest"),
        intent=state.get("intent", "shopping"),
        recipient=state.get("recipient", {}),
        occasion=state.get("occasion"),
        cultural_context=state.get("cultural_context"),
        budget=state.get("budget"),
        delivery_location=state.get("delivery_location"),
        delivery_date=state.get("delivery_date"),
        strategy=state.get("strategy", "best_value"),
        selected_product_ids=state.get("selected_product_ids", []),
        cart_items=state.get("cart_items", []),
        cart_quantities=state.get("cart_quantities", {}),
    )


@router.get(
    "/sessions/{session_id}/messages",
    response_model=SessionHistoryResponse,
)
async def session_messages(
    session_id: SessionId,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> SessionHistoryResponse:
    return SessionHistoryResponse(
        session_id=session_id,
        messages=await sessions.list_messages(session_id),
    )


@router.put(
    "/sessions/{session_id}/selection",
    response_model=ProductSelectionResponse,
)
async def update_product_selection(
    session_id: SessionId,
    payload: ProductSelectionRequest,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> ProductSelectionResponse:
    try:
        cart_items = await sessions.set_product_selected(
            session_id,
            payload.product_id,
            payload.selected,
            payload.product,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Session not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    state = await sessions.get(session_id)
    quantities = state.get("cart_quantities", {}) if state else {}
    return ProductSelectionResponse(
        session_id=session_id,
        selected_product_ids=[item.id for item in cart_items],
        cart_items=cart_items,
        quantities=quantities,
        total=sum(item.price * quantities.get(item.id, 1) for item in cart_items),
    )


@router.get("/sessions/{session_id}/cart", response_model=CartResponse)
async def session_cart(
    session_id: SessionId,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> CartResponse:
    state = await sessions.get(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found.")
    items = state.get("cart_items", [])
    quantities = state.get("cart_quantities", {})
    return CartResponse(
        session_id=session_id,
        items=items,
        quantities=quantities,
        total=sum(item.price * quantities.get(item.id, 1) for item in items),
    )


@router.patch(
    "/sessions/{session_id}/cart/{product_id}",
    response_model=CartResponse,
)
async def update_cart_quantity(
    session_id: SessionId,
    product_id: str,
    payload: CartQuantityRequest,
    sessions: Annotated[SessionRepository, Depends(get_session_repository)],
) -> CartResponse:
    try:
        items, quantities = await sessions.set_product_quantity(
            session_id,
            product_id,
            payload.quantity,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Session not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return CartResponse(
        session_id=session_id,
        items=items,
        quantities=quantities,
        total=sum(item.price * quantities.get(item.id, 1) for item in items),
    )
