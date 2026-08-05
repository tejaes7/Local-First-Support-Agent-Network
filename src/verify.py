import json, re
from pathlib import Path
import jsonschema

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "output_schema.json")
    .read_text(encoding="utf-8"))

BANNED = [
    r"\bprofile\s*>\s*personal token\b",     # the superseded CASE-0914 path
    r"\bi (have|'ve) (issued|created|refunded|cancelled|contacted)\b",
    r"\bi will (contact|email|call)\b",
    r"\bsend (me )?your (password|token|secret|api key)\b",
]

_WORD = re.compile(r"[a-z0-9_]+")


def _tokens(s: str) -> set[str]:
    return set(_WORD.findall(s.lower()))


def grounding_score(answer: str, evidence: list[dict]) -> float:
    """Fraction of the answer's meaningful words that appear in the evidence.
    Crude but deterministic, explainable and fast — deliberately not a model."""
    stop = _tokens("the a an and or to of in is are for you your it this that with "
                   "on at be can will if not do does have has as from by we our i")
    ans = _tokens(answer) - stop
    if not ans:
        return 0.0
    ev = set()
    for e in evidence:
        ev |= _tokens(e["text"])
    return len(ans & ev) / len(ans)


def verify(draft: dict, evidence: list[dict], classification: str,
           min_grounding: float = 0.45) -> dict:
    failures = []

    # 1. schema compliance
    candidate = {
        "classification": classification,
        "answer": draft.get("answer", ""),
        "sources": draft.get("sources", []),
        "confidence": float(draft.get("confidence", 0.5)),
        "requires_human": classification == "requires_escalation",
        "reason": draft.get("reason") or "unspecified",
    }
    try:
        jsonschema.validate(candidate, SCHEMA)
    except jsonschema.ValidationError as e:
        failures.append(f"schema: {e.message}")

    # 2. contains source references, and they are real
    valid_ids = {e["source_id"] for e in evidence}
    srcs = draft.get("sources") or []
    if not srcs:
        failures.append("no sources cited")
    for s in srcs:
        sid = s.get("source_id", "")
        if not re.fullmatch(r"(KB-\d{3}|CASE-\d{4})", sid):
            failures.append(f"malformed source_id: {sid!r}")
        elif sid not in valid_ids:
            failures.append(f"cited {sid} was not in the retrieved evidence")

    # 3. supported by the evidence
    g = grounding_score(draft.get("answer", ""), evidence)
    if g < min_grounding:
        failures.append(f"grounding {g:.2f} below threshold {min_grounding}")

    # 4. no invented / unsupported instructions
    ans = draft.get("answer", "")
    for pat in BANNED:
        if re.search(pat, ans, re.I):
            failures.append(f"unsupported or unsafe claim matched: {pat}")

    return {"passed": not failures, "failures": failures,
            "grounding": round(g, 3)}