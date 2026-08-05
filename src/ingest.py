import json, re
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
KB_DIR = DATA / "knowledge_base"
CASES = DATA / "resolved_cases.json"


@dataclass
class Chunk:
    chunk_id: str        # e.g. "KB-004#run-sequence"
    source_id: str       # e.g. "KB-004"  (what we cite)
    source_type: str     # "kb" | "case"
    title: str
    text: str
    status: str          # "current" | "resolved" | "escalated" | "superseded"
    meta: dict = field(default_factory=dict)


def _parse_frontmatter(raw: str):
    """Split the '---' YAML header off the top of a markdown file.
    Hand-rolled so we don't need a YAML dependency."""
    if not raw.startswith("---"):
        return {}, raw
    _, fm, body = raw.split("---", 2)
    meta = {}
    for line in fm.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def load_kb() -> list[Chunk]:
    chunks = []
    for path in sorted(KB_DIR.glob("*.md")):
        meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        doc_id = meta.get("document_id", path.stem)
        title = meta.get("title", path.stem)
        status = meta.get("status", "current")

        # split on '## ' headings; keep the intro as its own chunk
        parts = re.split(r"\n(?=## )", body.strip())
        for part in parts:
            part = part.strip()
            if not part:
                continue
            heading = part.splitlines()[0].lstrip("# ").strip()
            chunks.append(Chunk(
                chunk_id=f"{doc_id}#{_slug(heading)}",
                source_id=doc_id,
                source_type="kb",
                title=f"{title} — {heading}",
                text=part,
                status=status,
                meta={"file": path.name, "tags": meta.get("tags", ""),
                      "updated": meta.get("updated", "")},
            ))
    return chunks


def load_cases() -> list[Chunk]:
    data = json.loads(CASES.read_text(encoding="utf-8"))
    chunks = []
    for c in data["cases"]:
        lines = [
            f"Case {c['case_id']}: {c['title']}",
            f"Status: {c['status']} (product version {c['product_version']})",
            "Symptoms: " + "; ".join(c["symptoms"]),
            "Resolution: " + "; ".join(c["resolution"]),
        ]
        if c.get("important_limit"):
            lines.append("Important limit: " + c["important_limit"])
        if c.get("superseded_reason"):
            lines.append("SUPERSEDED — " + c["superseded_reason"])
        chunks.append(Chunk(
            chunk_id=c["case_id"],
            source_id=c["case_id"],
            source_type="case",
            title=c["title"],
            text="\n".join(lines),
            status=c["status"],
            meta={"source_documents": c.get("source_documents", [])},
        ))
    return chunks


def load_all() -> list[Chunk]:
    return load_kb() + load_cases()


if __name__ == "__main__":
    cs = load_all()
    print(f"{len(cs)} chunks")
    for c in cs[:5]:
        print(" ", c.chunk_id, "|", c.title[:60])
    print("superseded:", [c.source_id for c in cs if c.status == "superseded"])