import uuid

from app.graphs.shopping import build_shopping_graph
from app.integrations.llm import LLMGateway
from app.integrations.mcp import MCPGateway
from app.memory.repository import SessionRepository
from app.memory.state import ConciergeState
from app.schemas import (
    ChatRequest,
    ChatResponse,
    Language,
    Recipient,
    ShoppingContext,
)


class ConciergeService:
    def __init__(
        self,
        mcp: MCPGateway,
        sessions: SessionRepository,
        llm: LLMGateway | None = None,
    ) -> None:
        self.mcp = mcp
        self.sessions = sessions
        self.graph = build_shopping_graph(mcp, llm)

    async def converse(
        self,
        request: ChatRequest,
        correlation_id: str,
        *,
        budget: float | None = None,
        location: str | None = None,
    ) -> ChatResponse:
        conversation_id = str(uuid.uuid4())
        previous = await self.sessions.get(request.session_id)
        previous = previous or {}
        initial: ConciergeState = {
            "session_id": request.session_id,
            "conversation_id": conversation_id,
            "correlation_id": correlation_id,
            "message": request.message,
            "language_hint": request.language,
            "language": previous.get("language", Language.AUTO),
            "customer_type": previous.get("customer_type", "guest"),
            "intent": previous.get("intent", "shopping"),
            "occasion": previous.get("occasion"),
            "cultural_context": previous.get("cultural_context"),
            "budget": budget if budget is not None else previous.get("budget"),
            "delivery_location": (
                location if location is not None else previous.get("delivery_location")
            ),
            "delivery_date": previous.get("delivery_date"),
            "strategy": previous.get("strategy", "best_value"),
            "recipient": previous.get("recipient", Recipient()),
            "selected_product_ids": previous.get("selected_product_ids", []),
            "cart_items": previous.get("cart_items", []),
            "cart_quantities": previous.get("cart_quantities", {}),
            "recommendations": previous.get("recommendations", []),
            "bundles": previous.get("bundles", []),
            "delivery_quote": previous.get("delivery_quote"),
            "checkout": None,
            "tracking": None,
            "agent_events": [],
            "errors": [],
        }
        result: ConciergeState = await self.graph.ainvoke(initial)
        await self.sessions.set(request.session_id, result)
        response = self._to_response(result)
        await self.sessions.save_turn(
            request.session_id,
            request.message,
            response.response,
            result,
        )
        return response

    def _to_response(self, state: ConciergeState) -> ChatResponse:
        context = ShoppingContext(
            session_id=state["session_id"],
            language=state.get("language", Language.AUTO),
            normalized_message=state.get("normalized_message", ""),
            customer_type=state.get("customer_type", "guest"),
            intent=state.get("intent", "shopping"),
            recipient=state.get("recipient", Recipient()),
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
        return ChatResponse(
            conversation_id=state["conversation_id"],
            response=state.get("response", ""),
            context=context,
            recommendations=state.get("recommendations", []),
            bundles=state.get("bundles", []),
            delivery_quote=state.get("delivery_quote"),
            checkout=state.get("checkout"),
            tracking=state.get("tracking"),
            agent_events=state.get("agent_events", []),
            correlation_id=state["correlation_id"],
        )
