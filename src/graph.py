import logging
from langgraph.graph import StateGraph, START, END

from .state import AgentState
from .config import MAX_ATTEMPTS
from . import nodes

log = logging.getLogger("orbitdesk")


# ---------- routers: pure functions, no model calls ----------
def route_after_triage(state: AgentState) -> str:
    c = state["classification"]
    if c == "out_of_scope":
        return "refuse"
    if c == "requires_clarification":
        return "clarify"
    return "retrieve"                     # answerable & requires_escalation both retrieve


def route_after_retrieve(state: AgentState) -> str:
    # deterministic evidence-quality gate
    if not state["evidence"] or state["top_score"] < 0.25:
        return "safe_failure"
    return "generate"


def route_after_verify(state: AgentState) -> str:
    if state["verification"]["passed"]:
        return "finalize"
    if state["attempts"] < MAX_ATTEMPTS:   # ← THE LOOP GUARD
        return "generate"                  # ← THE RETRY EDGE
    return "safe_failure"


def build_graph(llm, retriever):
    g = StateGraph(AgentState)

    g.add_node("triage",       lambda s: nodes.triage_node(s, llm))
    g.add_node("retrieve",     nodes.make_retrieve_node(retriever))
    g.add_node("generate",     nodes.make_generate_node(llm))
    g.add_node("verify",       nodes.verify_node)
    g.add_node("finalize",     nodes.finalize_node)
    g.add_node("clarify",      nodes.clarify_node)
    g.add_node("refuse",       nodes.refuse_node)
    g.add_node("safe_failure", nodes.safe_failure_node)

    g.add_edge(START, "triage")
    g.add_conditional_edges("triage", route_after_triage,
                            {"retrieve": "retrieve", "clarify": "clarify",
                             "refuse": "refuse"})
    g.add_conditional_edges("retrieve", route_after_retrieve,
                            {"generate": "generate", "safe_failure": "safe_failure"})
    g.add_edge("generate", "verify")
    g.add_conditional_edges("verify", route_after_verify,
                            {"finalize": "finalize", "generate": "generate",
                             "safe_failure": "safe_failure"})
    for terminal in ("finalize", "clarify", "refuse", "safe_failure"):
        g.add_edge(terminal, END)

    return g.compile()