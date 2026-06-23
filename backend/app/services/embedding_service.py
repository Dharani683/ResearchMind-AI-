import logging
import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

_model = None

def get_model() -> SentenceTransformer:
    """Lazy loader for SentenceTransformer model."""
    global _model
    if _model is None:
        logger.info("Loading SentenceTransformer model 'all-MiniLM-L6-v2'...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("SentenceTransformer model loaded successfully.")
    return _model

def generate_embeddings(texts: list[str]) -> np.ndarray:
    """
    Converts a list of strings into a numpy float32 array of embeddings.
    """
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_model()
    logger.info("Generating embeddings for %d text chunks", len(texts))
    try:
        embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return np.array(embeddings, dtype=np.float32)
    except Exception as exc:
        logger.error("Failed to generate embeddings: %s", exc)
        raise
