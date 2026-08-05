from typing import Literal, TypedDict, Any

Classification = Literal[
    "answerable", "requires_clarification",
    "requires_escalation", "out_of_scope", "safe_failure",
]


class AgentState(TypedDict, total=False):
    # --- input ---
    question: str
    question_id: str

    # --- triage ---
    classification: Classification
    triage_reason: str
    triage_method: str            # "rule" or "model" — shows the deterministic split

    # --- retrieval ---
    evidence: list[dict[str, Any]]     # [{source_id, chunk_id, title, text, score}]
    top_score: float
    excluded_sources: list[str]        # superseded items we filtered out

    # --- generation ---
    draft: dict[str, Any]              # the model's proposed response object
    attempts: int                      # LOOP GUARD

    # --- verification ---
    verification: dict[str, Any]       # {passed: bool, failures: [...], grounding: float}
    feedback: str                      # what the reviser must fix

    # --- output ---
    response: dict[str, Any]           # the final schema-valid object
    trace: list[str]                   # node execution log
    warnings: list[str]