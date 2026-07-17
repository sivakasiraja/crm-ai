from __future__ import annotations

from typing import Any, TypedDict

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from app.settings import settings

from app.database import get_db

from app.tools.log_interaction import log_interaction_logic
from app.tools.edit_interaction import edit_interaction_logic
from app.tools.followup import followup_recommendation_logic
from app.tools.materials import material_recommendation_logic


class CRMState(TypedDict):
    user_message: str
    active_interaction_id: int | None
    intent: str
    extracted_data: dict

    selected_hcp: dict
    interaction: dict
    recommendations: list
    database_status: str
    final_response: str
    chat_reply: str



_INTENT_VALUES = {
    "log",
    "edit",
    "hcp_search",
    "followup",
    "material",
}


def classify_intent(state: CRMState) -> CRMState:
    """LLM-based intent classifier."""


    if not settings.GROQ_API_KEY:
        raise RuntimeError("Missing GROQ_API_KEY")

    llm = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        temperature=0,
    )

    prompt = f"""
Classify the user's message into EXACTLY ONE of the following intents.

log
edit
hcp_search
followup
material

Definitions:

log = log a new HCP interaction
edit = modify an existing interaction
hcp_search = search an HCP
followup = generate follow-up recommendations
material = recommend brochures, samples, PDFs or marketing material

Return ONLY ONE WORD.

User:
{state["user_message"]}
"""

    response = llm.invoke(
        [
            SystemMessage(content="You are an intent classifier."),
            HumanMessage(content=prompt),
        ]
    )

    intent = (
        getattr(response, "content", "")
        .strip()
        .lower()
        .replace(".", "")
        .replace(",", "")
        .split()[0]
    )

    if intent not in _INTENT_VALUES:
        for value in _INTENT_VALUES:
            if value in intent:
                intent = value
                break
        else:
            intent = "log"

    state["intent"] = intent
    # Log the routing decision immediately after classification.
    print("Intent:", intent)
    return state




def log_interaction_tool(state: CRMState) -> CRMState:
    # Perform DB insert + state updates
    with next(get_db()) as db:  # type: ignore
        return log_interaction_logic(state, db)


def edit_interaction_tool(state: CRMState) -> CRMState:
    # Perform DB patch + state updates
    with next(get_db()) as db:  # type: ignore
        return edit_interaction_logic(state, db)



def hcp_lookup_tool(state: CRMState) -> CRMState:
    state["final_response"] = "hcp_lookup_tool called"
    return state


def followup_recommendation_tool(state: CRMState) -> CRMState:
    # Generate and persist follow-up suggestions after successful logging
    with next(get_db()) as db:  # type: ignore
        return followup_recommendation_logic(state, db)




def material_recommendation_tool(state: CRMState) -> CRMState:
    # Recommend and attach materials/samples to active interaction
    with next(get_db()) as db:  # type: ignore
        return material_recommendation_logic(state, db)


def update_database_stub(state: CRMState) -> CRMState:
    state["database_status"] = "stub_update_complete"
    return state


def _route_by_intent(state: CRMState) -> str:
    """Route based on classifier intent + lightweight keyword safety/material checks.

    Important: "material" messages can be either:
      - standalone requests (state already has active_interaction_id) -> run material tool
      - part of a new interaction (no active_interaction_id yet) -> log first
    """

    intent = state.get("intent")
    # Routing decision should be immediately visible for diagnostics.
    if intent == "material":
        if state.get("active_interaction_id"):
            route = "material"
        else:
            route = "log"
        print("Routing to:", route)
        return route

    # Otherwise, do lightweight keyword routing to catch safety/material/sample requests.
    msg = (state.get("user_message") or "").lower()
    material_keywords = [
        "brochure",
        "safety",
        "clinical study",
        "study pdf",
        "dosage guide",
        "dosage",
        "patient information",
        "sample",
        "samples",
        "kit",
    ]
    if any(k in msg for k in material_keywords):
        # Keywords imply the message wants materials; apply same interaction-exists logic.
        if state.get("active_interaction_id"):
            route = "material"
        else:
            route = "log"
        print("Routing to:", route)
        return route

    route = state["intent"]
    print("Routing to:", route)
    return route





def _log_node_state(node_name: str, state: CRMState, when: str) -> None:
    # Centralized, consistent structured-ish logging for node transitions
    try:
        active_id = state.get("active_interaction_id")
    except Exception:
        active_id = None

    try:
        interaction = state.get("interaction")
    except Exception:
        interaction = None

    try:
        recommendations = state.get("recommendations")
    except Exception:
        recommendations = None

    try:
        chat_reply = state.get("chat_reply")
    except Exception:
        chat_reply = None

    try:
        final_response = state.get("final_response")
    except Exception:
        final_response = None

    print("=" * 80)
    print("NODE:", node_name)
    print("WHEN:", when)
    print("active_interaction_id:", active_id)
    print("interaction:", interaction)
    print("recommendations:", recommendations)
    print("chat_reply:", chat_reply)
    print("final_response:", final_response)
    print("=" * 80)



def _wrap_node(node_name: str, fn):
    def _wrapped(state: CRMState) -> CRMState:
        _log_node_state(node_name, state, "BEFORE")
        out = fn(state)
        # TypedDict mutation/return conventions vary; log the returned state if possible
        _log_node_state(node_name, out, "AFTER")
        return out

    # keep metadata friendly for debugging
    _wrapped.__name__ = f"wrapped_{node_name}"
    return _wrapped


def build_graph():
    graph = StateGraph(CRMState)

    graph.add_node("classify_intent", _wrap_node("classify_intent", classify_intent))

    graph.add_node("log_interaction_tool", _wrap_node("log_interaction_tool", log_interaction_tool))
    graph.add_node("edit_interaction_tool", _wrap_node("edit_interaction_tool", edit_interaction_tool))
    graph.add_node("hcp_lookup_tool", _wrap_node("hcp_lookup_tool", hcp_lookup_tool))
    graph.add_node(
        "followup_recommendation_tool",
        _wrap_node("followup_recommendation_tool", followup_recommendation_tool),
    )
    graph.add_node(
        "material_recommendation_tool",
        _wrap_node("material_recommendation_tool", material_recommendation_tool),
    )

    graph.add_node("update_database", _wrap_node("update_database", update_database_stub))

    graph.add_edge(START, "classify_intent")

    graph.add_conditional_edges(
        "classify_intent",
        _route_by_intent,
        {
            "log": "log_interaction_tool",
            "edit": "edit_interaction_tool",
            "hcp_search": "hcp_lookup_tool",
            "followup": "followup_recommendation_tool",
            "material": "material_recommendation_tool",
        },
    )

    # After each tool, update DB then end
    graph.add_edge("log_interaction_tool", "material_recommendation_tool")

    graph.add_edge("material_recommendation_tool", "followup_recommendation_tool")
    graph.add_edge("followup_recommendation_tool", "update_database")

    graph.add_edge("edit_interaction_tool", "update_database")
    graph.add_edge("hcp_lookup_tool", "update_database")

    graph.add_edge("update_database", END)


    return graph.compile()



_graph = build_graph()


def run_agent(
    user_message: str,
    active_interaction_id: int | None = None,
    db_session=None,
) -> CRMState:
    # db_session is currently unused by the graph; DB is opened inside tools.
    print("run_agent() entry")
    print("message =", user_message)
    print("interaction_id =", active_interaction_id)

    initial: CRMState = {
        "user_message": user_message,
        "intent": "",

        "extracted_data": {},
        "selected_hcp": {},
        "interaction": {},
        "active_interaction_id": active_interaction_id,
        "recommendations": [],

        "database_status": "",
        "final_response": "",
        "chat_reply": "",
    }

    print("run_agent initial state:")
    print(initial)

    try:
        print("Starting graph invoke")
        state = _graph.invoke(initial)
        print("graph completion state:")
        print(state)
        print("run_agent() returned state")
        return state
    except Exception as e:
        import traceback

        print("run_agent exception:", repr(e))
        traceback.print_exc()
        raise






