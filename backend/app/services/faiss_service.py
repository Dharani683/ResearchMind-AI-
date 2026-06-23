import os
import json
import logging
import faiss
import numpy as np

logger = logging.getLogger(__name__)

# Base FAISS directory
FAISS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "faiss_indexes")

def save_faiss_index(document_id: str, embeddings: np.ndarray, metadata: list[dict]) -> tuple[str, str]:
    """
    Creates a FAISS index, writes it to disk, and saves a metadata JSON file mapping vectors to chunk info.
    Returns relative paths to the index and metadata files.
    """
    # 10. Automatically create faiss_indexes directory if missing
    os.makedirs(FAISS_DIR, exist_ok=True)

    index_path = os.path.join(FAISS_DIR, f"{document_id}.index")
    metadata_path = os.path.join(FAISS_DIR, f"{document_id}_metadata.json")

    logger.info("Building FAISS index for document %s", document_id)
    try:
        # Build IndexFlatL2 index
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings)
        
        # Save index file
        faiss.write_index(index, index_path)
        logger.info("FAISS index saved successfully to %s", index_path)
    except Exception as exc:
        logger.error("Failed to build or save FAISS index for document %s: %s", document_id, exc)
        raise ValueError("FAISS index save failure.") from exc

    try:
        # Save metadata file
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        logger.info("FAISS metadata saved successfully to %s", metadata_path)
    except Exception as exc:
        logger.error("Failed to save FAISS metadata for document %s: %s", document_id, exc)
        # Cleanup index if metadata fails
        if os.path.exists(index_path):
            os.remove(index_path)
        raise ValueError("FAISS metadata save failure.") from exc

    rel_index_path = f"faiss_indexes/{document_id}.index"
    rel_metadata_path = f"faiss_indexes/{document_id}_metadata.json"
    return rel_index_path, rel_metadata_path

def check_index_status(document_id: str) -> tuple[bool, bool]:
    """Checks if the FAISS index and metadata files exist for a document."""
    index_path = os.path.join(FAISS_DIR, f"{document_id}.index")
    metadata_path = os.path.join(FAISS_DIR, f"{document_id}_metadata.json")
    return os.path.exists(index_path), os.path.exists(metadata_path)
