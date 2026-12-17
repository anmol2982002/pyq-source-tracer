from __future__ import annotations

import importlib.util
import os
import threading
from typing import Iterable, Optional

import numpy as np

from app.config import EMBED_MODEL_NAME, LOW_MEMORY_MODE, MODELS_DIR, RERANK_MODEL_NAME


class ModelHub:
    """Lazy-loaded singleton holding local ONNX embedding & cross-encoder reranker models."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._embedder = None
        self._reranker = None

    def is_available(self) -> bool:
        if LOW_MEMORY_MODE or os.environ.get("LOW_MEMORY_MODE", "false").lower() in {"1", "true", "yes"}:
            return False
        return importlib.util.find_spec("fastembed") is not None

    def _get_embedder(self):
        with self._lock:
            if self._embedder is None:
                from fastembed import TextEmbedding

                MODELS_DIR.mkdir(parents=True, exist_ok=True)
                self._embedder = TextEmbedding(
                    model_name=EMBED_MODEL_NAME,
                    cache_dir=str(MODELS_DIR),
                )
            return self._embedder

    def _get_reranker(self):
        with self._lock:
            if self._reranker is None:
                from fastembed.rerank.cross_encoder import TextCrossEncoder

                MODELS_DIR.mkdir(parents=True, exist_ok=True)
                self._reranker = TextCrossEncoder(
                    model_name=RERANK_MODEL_NAME,
                    cache_dir=str(MODELS_DIR),
                )
            return self._reranker

    def embed_documents(
        self,
        texts: list[str],
        batch_size: int = 32,
        progress_cb=None,
    ) -> np.ndarray:
        if not texts:
            return np.zeros((0, 768), dtype=np.float32)
        emb = self._get_embedder()
        total = len(texts)
        vecs: list[np.ndarray] = []
        chunk_step = max(batch_size * 4, 128)
        for start in range(0, total, chunk_step):
            sub = texts[start : start + chunk_step]
            vecs.extend(emb.passage_embed(sub, batch_size=batch_size))
            if progress_cb:
                progress_cb(min(total, start + len(sub)), total)
        mat = np.asarray(vecs, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return mat / norms

    def embed_queries(self, queries: list[str]) -> np.ndarray:
        if not queries:
            return np.zeros((0, 768), dtype=np.float32)
        emb = self._get_embedder()
        vecs = list(emb.query_embed(queries))
        mat = np.asarray(vecs, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return mat / norms

    def rerank(self, query: str, documents: list[str]) -> list[float]:
        if not documents:
            return []
        rr = self._get_reranker()
        scores = list(rr.rerank(query, documents))
        return [float(s) for s in scores]


_HUB: Optional[ModelHub] = None


def get_model_hub() -> ModelHub:
    global _HUB
    if _HUB is None:
        _HUB = ModelHub()
    return _HUB
