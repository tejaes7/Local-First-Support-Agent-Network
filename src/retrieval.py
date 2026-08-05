import time
import numpy as np
from sentence_transformers import SentenceTransformer

from .config import EMBED_MODEL, EMBED_REVISION, TOP_K
from .ingest import Chunk, load_all


class Retriever:
    def __init__(self, chunks: list[Chunk] | None = None):
        self.chunks = chunks if chunks is not None else load_all()
        t0 = time.perf_counter()
        self.model = SentenceTransformer(EMBED_MODEL, revision=EMBED_REVISION)
        self.load_seconds = time.perf_counter() - t0

        texts = [f"{c.title}\n{c.text}" for c in self.chunks]
        self.matrix = self.model.encode(
            texts, normalize_embeddings=True, show_progress_bar=False
        )  # shape: (n_chunks, 384)

    def search(self, query: str, k: int = TOP_K, include_superseded: bool = False):
        """Returns [(Chunk, score)] sorted best-first."""
        q = self.model.encode([query], normalize_embeddings=True)[0]
        scores = self.matrix @ q          # cosine similarity (vectors are normalised)
        order = np.argsort(-scores)

        hits, excluded = [], []
        for i in order:
            c = self.chunks[i]
            if c.status == "superseded" and not include_superseded:
                excluded.append(c.source_id)      # remember it, for a warning
                continue
            hits.append((c, float(scores[i])))
            if len(hits) >= k:
                break
        self.last_excluded = sorted(set(excluded))
        return hits