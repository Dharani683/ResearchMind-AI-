import logging
from app.agents.state import ResearchState
from app.services.citation_service import format_citations

logger = logging.getLogger(__name__)

def run_citation_agent(state: ResearchState) -> dict:
    """
    Citation Agent: Gathers and formats sources and citations from retrieved chunks.
    """
    logger.info("Executing Citation Agent node...")
    chunks = state.get("retrieved_chunks", [])
    
    citations = []
    for c in chunks:
        citations.append({
            "document_id": c.get("document_id", ""),
            "document_name": c.get("document_name", ""),
            "page_number": int(c.get("page_number", 0)),
            "chunk_index": int(c.get("chunk_index", 0)),
            "score": float(c.get("score", 0.0))
        })
        
    formatted = format_citations(citations)
    return {"citations": formatted}
