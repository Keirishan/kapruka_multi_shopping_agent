from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.agents import (
    BudgetOptimizationAgent,
    BundleBuilderAgent,
    CheckoutAgent,
    CulturalIntelligenceAgent,
    DeliveryIntelligenceAgent,
    IntentAgent,
    LifeEventAgent,
    MultilingualUnderstandingAgent,
    OrderTrackingAgent,
    PersonalizationAgent,
    ProductDiscoveryAgent,
    RecipientAgent,
    ShoppingOrchestratorAgent,
    ShoppingStrategyAgent,
)
from app.integrations.llm import LLMGateway
from app.integrations.mcp import MCPGateway
from app.memory.state import ConciergeState


async def analysis_dispatch(state: ConciergeState) -> dict:
    return {}


def route_workflow(state: ConciergeState) -> Literal["analysis_dispatch", "order_tracking"]:
    return "order_tracking" if state.get("workflow") == "tracking" else "analysis_dispatch"


def route_checkout(state: ConciergeState) -> Literal["checkout", "compose"]:
    text = state.get("normalized_message", "")
    requested = any(
        term in text
        for term in (
            "checkout",
            "buy now",
            "pay now",
            "place order",
            "shopping confirm",
            "confirm shopping",
            "proceed to checkout",
        )
    )
    return "checkout" if requested else "compose"


async def compose_response(state: ConciergeState) -> dict:
    if state.get("tracking"):
        tracking = state["tracking"]
        response = (
            f"Order {tracking.order_id} is {tracking.status.replace('_', ' ')}. "
            f"Estimated arrival: {tracking.eta or 'pending confirmation'}."
        )
    elif not state.get("recommendations"):
        response = (
            "I understand what you need, but I could not retrieve validated Kapruka products "
            "right now. Please try again shortly."
        )
        cart_count = len(state.get("cart_items", []))
        if cart_count:
            response += (
                f" Your existing cart is safe with {cart_count} item"
                f"{'s' if cart_count != 1 else ''}; nothing was removed or ordered."
            )
    else:
        recipient = state.get("recipient")
        who = f" for your {recipient.relationship}" if recipient and recipient.relationship else ""
        occasion_text = f" for {state['occasion']}" if state.get("occasion") else ""
        budget_text = (
            f" around LKR {state['budget']:,.0f}" if state.get("budget") else ""
        )
        response = (
            f"I found {len(state['recommendations'])} Kapruka options{who}"
            f"{occasion_text}. I also shaped {len(state.get('bundles', []))} "
            f"bundle choices{budget_text}."
        )
        cart_count = len(state.get("cart_items", []))
        if cart_count:
            response += (
                f" Your cart keeps {cart_count} item"
                f"{'s' if cart_count != 1 else ''} across this shopping session."
            )
        if state.get("delivery_quote"):
            quote = state["delivery_quote"]
            if quote.available:
                response += (
                    f" Delivery to {quote.location} is available on "
                    f"{quote.estimated_date} for LKR {quote.cost:,.0f}."
                )
            else:
                response += (
                    f" Your requested delivery date is unavailable. Kapruka's next "
                    f"available date for {quote.location} is {quote.estimated_date}."
                )
            response += (
                " Next, confirm your selected items and enter the recipient's name, "
                "phone number, and full delivery address to create checkout."
            )
        elif state.get("delivery_location"):
            response += (
                f" Kapruka needs a more specific zone for {state['delivery_location']} "
                "(for example, Colombo 03) before I can confirm delivery."
            )
        else:
            response += " Tell me the delivery town and I’ll validate timing and cost."
    return {"response": response}


def build_shopping_graph(mcp: MCPGateway, llm: LLMGateway | None = None):
    graph = StateGraph(ConciergeState)
    multilingual = MultilingualUnderstandingAgent(llm)
    orchestrator = ShoppingOrchestratorAgent()
    intent = IntentAgent()
    life_event = LifeEventAgent()
    cultural = CulturalIntelligenceAgent()
    recipient = RecipientAgent()
    strategy = ShoppingStrategyAgent()
    product = ProductDiscoveryAgent(mcp)
    bundle = BundleBuilderAgent()
    budget = BudgetOptimizationAgent()
    delivery = DeliveryIntelligenceAgent(mcp)
    personalization = PersonalizationAgent()
    checkout = CheckoutAgent(mcp)
    tracking = OrderTrackingAgent(mcp)

    graph.add_node("multilingual", multilingual.run)
    graph.add_node("orchestrator", orchestrator.run)
    graph.add_node("analysis_dispatch", analysis_dispatch)
    graph.add_node("intent", intent.run)
    graph.add_node("life_event", life_event.run)
    graph.add_node("cultural", cultural.run)
    graph.add_node("recipient", recipient.run)
    graph.add_node("strategy", strategy.run)
    graph.add_node("product_discovery", product.run)
    graph.add_node("bundle_builder", bundle.run)
    graph.add_node("budget_optimization", budget.run)
    graph.add_node("delivery_intelligence", delivery.run)
    graph.add_node("personalization", personalization.run)
    graph.add_node("checkout", checkout.run)
    graph.add_node("order_tracking", tracking.run)
    graph.add_node("compose", compose_response)

    graph.add_edge(START, "multilingual")
    graph.add_edge("multilingual", "orchestrator")
    graph.add_conditional_edges("orchestrator", route_workflow)
    graph.add_edge("analysis_dispatch", "intent")
    graph.add_edge("analysis_dispatch", "life_event")
    graph.add_edge("analysis_dispatch", "cultural")
    graph.add_edge("analysis_dispatch", "recipient")
    graph.add_edge(["intent", "life_event", "cultural", "recipient"], "strategy")
    graph.add_edge("strategy", "product_discovery")
    graph.add_edge("product_discovery", "bundle_builder")
    graph.add_edge("bundle_builder", "budget_optimization")
    graph.add_edge("budget_optimization", "delivery_intelligence")
    graph.add_edge("delivery_intelligence", "personalization")
    graph.add_conditional_edges("personalization", route_checkout)
    graph.add_edge("checkout", "compose")
    graph.add_edge("order_tracking", "compose")
    graph.add_edge("compose", END)
    return graph.compile()
