import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

def format_citations(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Formats source references, removes duplicates, and sorts by score descending.
    """
    if not sources:
        return []

    seen = {}
    for src in sources:
        page = src.get("page_number")
        chunk_idx = src.get("chunk_index")
        score = src.get("score", 0.0)
        
        if page is None or chunk_idx is None:
            continue
            
        key = (page, chunk_idx)
        # Keep the one with the highest score if duplicates exist
        if key not in seen or score > seen[key]["score"]:
            seen[key] = {
                "page_number": int(page),
                "chunk_index": int(chunk_idx),
                "score": float(score)
            }
            
    # Sort by score descending
    formatted = list(seen.values())
    formatted.sort(key=lambda x: x["score"], reverse=True)
    return formatted

def calculate_confidence(sources: List[Dict[str, Any]]) -> float:
    """
    Calculates the average similarity score of retrieved chunks.
    """
    if not sources:
        return 0.0
    scores = [src.get("score", 0.0) for src in sources if src.get("score") is not None]
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 4)
