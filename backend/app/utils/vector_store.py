"""FAISS vector store for RAG (Retrieval Augmented Generation)."""

import os
import json
import logging
import hashlib
import numpy as np
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

_index = None
_embedder = None
_doc_store: list[dict] = []  # Simple doc metadata store
_doc_store_path = ""


def _get_embedder():
    """Lazy-load the sentence transformer model."""
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info(f"Loaded embedding model: {settings.EMBEDDING_MODEL}")
        except ImportError:
            logger.warning("sentence-transformers not installed, vector store disabled")
            return None
    return _embedder


def _get_or_create_index(dimension: int = 384):
    """Get or create FAISS index."""
    global _index
    if _index is None:
        try:
            import faiss
            index_path = os.path.join(settings.VECTOR_STORE_PATH, "index.faiss")
            if os.path.exists(index_path):
                _index = faiss.read_index(index_path)
                logger.info(f"Loaded FAISS index with {_index.ntotal} vectors")
            else:
                os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
                _index = faiss.IndexFlatIP(dimension)  # Inner product (cosine after normalization)
                logger.info("Created new FAISS index")
        except ImportError:
            logger.warning("faiss-cpu not installed, vector store disabled")
            return None
    return _index


def _load_doc_store():
    """Load document metadata store."""
    global _doc_store, _doc_store_path
    _doc_store_path = os.path.join(settings.VECTOR_STORE_PATH, "doc_store.json")
    if os.path.exists(_doc_store_path):
        with open(_doc_store_path, "r") as f:
            _doc_store = json.load(f)
    else:
        _doc_store = []


def _save_doc_store():
    """Save document metadata store."""
    os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
    with open(_doc_store_path, "w") as f:
        json.dump(_doc_store, f)


async def add_documents(
    texts: list[str],
    metadata: Optional[list[dict]] = None,
) -> int:
    """Add documents to the vector store."""
    embedder = _get_embedder()
    if embedder is None:
        return 0

    index = _get_or_create_index()
    if index is None:
        return 0

    _load_doc_store()

    # Generate embeddings
    embeddings = embedder.encode(texts, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype=np.float32)

    # Add to FAISS
    start_idx = index.ntotal
    index.add(embeddings)

    # Store metadata
    for i, text in enumerate(texts):
        doc = {
            "id": start_idx + i,
            "text": text,
            "hash": hashlib.md5(text.encode()).hexdigest(),
            "metadata": metadata[i] if metadata and i < len(metadata) else {},
        }
        _doc_store.append(doc)

    # Persist
    import faiss
    faiss.write_index(index, os.path.join(settings.VECTOR_STORE_PATH, "index.faiss"))
    _save_doc_store()

    logger.info(f"Added {len(texts)} documents to vector store (total: {index.ntotal})")
    return len(texts)


async def search(
    query: str,
    top_k: int = 5,
    min_score: float = 0.3,
) -> list[dict]:
    """Search the vector store for similar documents."""
    embedder = _get_embedder()
    if embedder is None:
        return []

    index = _get_or_create_index()
    if index is None or index.ntotal == 0:
        return []

    _load_doc_store()

    # Generate query embedding
    query_embedding = embedder.encode([query], normalize_embeddings=True)
    query_embedding = np.array(query_embedding, dtype=np.float32)

    # Search
    scores, indices = index.search(query_embedding, min(top_k, index.ntotal))

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or score < min_score:
            continue
        if idx < len(_doc_store):
            result = {
                **_doc_store[idx],
                "score": float(score),
            }
            results.append(result)

    return results


async def get_store_stats() -> dict:
    """Get vector store statistics."""
    index = _get_or_create_index()
    _load_doc_store()
    return {
        "total_vectors": index.ntotal if index else 0,
        "total_documents": len(_doc_store),
        "store_path": settings.VECTOR_STORE_PATH,
    }
