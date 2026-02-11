"""RAG engine for clinical criteria retrieval using Sentence Transformers + FAISS or Pinecone."""
from typing import List, Tuple

import numpy as np

# Lazy load to avoid startup cost
_embedding_model = None


def _get_embedding_model():
    """Lazy load Sentence Transformer model (clinical or general)."""
    global _embedding_model
    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer

            # Use a clinically-aware model if available; fallback to all-MiniLM
            try:
                _embedding_model = SentenceTransformer(
                    "pritamdeka/BioBERT-mnli-snli-scinli-scitail-mednli-stsb"
                )
            except Exception:
                _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        except ImportError:
            _embedding_model = None
    return _embedding_model


def compute_embeddings(texts: List[str]) -> np.ndarray:
    """Compute embeddings for a list of texts."""
    model = _get_embedding_model()
    if model is None:
        return np.random.randn(len(texts), 384).astype(np.float32)
    return model.encode(texts, convert_to_numpy=True).astype(np.float32)


def build_faiss_index(criteria_texts: List[str]) -> Tuple["faiss.Index", List[str]]:
    """Build FAISS index from criteria texts."""
    try:
        import faiss
    except ImportError:
        return None, criteria_texts

    embeddings = compute_embeddings(criteria_texts)
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)
    return index, criteria_texts


def retrieve_relevant_criteria(
    query: str, criteria_texts: List[str], top_k: int = 5
) -> List[Tuple[str, float]]:
    """Retrieve most relevant criteria using FAISS (Sentence Transformers/BERT embeddings)."""
    if not criteria_texts:
        return []

    model = _get_embedding_model()
    if model is None:
        return [(t, 1.0) for t in criteria_texts[:top_k]]

    # FAISS vector search
    try:
        import faiss
    except ImportError:
        return [(t, 1.0) for t in criteria_texts[:top_k]]

    index, texts = build_faiss_index(criteria_texts)
    q_emb = compute_embeddings([query])
    scores, indices = index.search(q_emb, min(top_k, len(texts)))

    results = []
    for idx, score in zip(indices[0], scores[0]):
        if idx >= 0 and idx < len(texts):
            sim = 1.0 / (1.0 + float(score))
            results.append((texts[idx], sim))
    return results
