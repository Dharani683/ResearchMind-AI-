import os
import json
import logging
import faiss
import numpy as np

from app.services.embedding_service import generate_embeddings
from app.services.faiss_service import FAISS_DIR

logger = logging.getLogger(__name__)

def retrieve_relevant_chunks(document_id: str, query: str, k: int = 5) -> list[dict]:
    """
    Retrieves the top k relevant chunks for a given query and document.
    """
    index_path = os.path.join(FAISS_DIR, f"{document_id}.index")
    metadata_path = os.path.join(FAISS_DIR, f"{document_id}_metadata.json")

    # Handle missing files
    if not os.path.exists(index_path):
        logger.error("FAISS index file not found at %s for document %s", index_path, document_id)
        raise FileNotFoundError(f"FAISS index file for document {document_id} was not found.")
        
    if not os.path.exists(metadata_path):
        logger.error("FAISS metadata file not found at %s for document %s", metadata_path, document_id)
        raise FileNotFoundError(f"FAISS metadata file for document {document_id} was not found.")

    # Load FAISS index
    try:
        index = faiss.read_index(index_path)
    except Exception as exc:
        logger.exception("Failed to load FAISS index for document %s: %s", document_id, exc)
        raise ValueError("Failed to load FAISS index.") from exc

    # Load metadata JSON
    try:
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    except Exception as exc:
        logger.exception("Failed to load FAISS metadata for document %s: %s", document_id, exc)
        raise ValueError("Failed to load metadata file.") from exc

    # Handle empty documents
    if not metadata:
        logger.warning("Empty metadata list for document %s", document_id)
        return []

    # Generate query embedding
    try:
        query_embeddings = generate_embeddings([query])
        query_embeddings = np.array(query_embeddings, dtype=np.float32)
    except Exception as exc:
        logger.exception("Failed to generate query embedding: %s", exc)
        raise ValueError("Failed to generate query embedding.") from exc

    # Perform similarity search
    actual_k = min(k, index.ntotal)
    if actual_k <= 0:
        logger.warning("No vectors stored in FAISS index for document %s", document_id)
        return []

    try:
        distances, indices = index.search(query_embeddings, actual_k)
    except Exception as exc:
        logger.exception("FAISS search execution failed: %s", exc)
        raise ValueError("FAISS search failed.") from exc

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1 or idx >= len(metadata):
            continue
            
        chunk_info = metadata[idx]
        
        # Convert L2 distance to a score in [0, 1] range
        score = float(1.0 / (1.0 + float(dist)))
        
        results.append({
            "chunk_id": chunk_info.get("chunk_id", ""),
            "document_id": chunk_info.get("document_id", ""),
            "page_number": int(chunk_info.get("page_number", 0)),
            "chunk_index": int(chunk_info.get("chunk_index", 0)),
            "score": round(score, 4),
            "chunk_text": chunk_info.get("chunk_text", "")
        })

    return results
