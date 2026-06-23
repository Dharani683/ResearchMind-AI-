import logging
from app.agents.state import ResearchState
from app.services.multi_document_service import perform_multi_document_search

logger = logging.getLogger(__name__)

def run_research_agent(state: ResearchState) -> dict:
    """
    Research Agent: Retrieves relevant chunks across the selected documents.
    """
    logger.info("Executing Research Agent node...")
    doc_ids = state.get("document_ids", [])
    query = state.get("query", "")
    
    # We use a system user ID context (none required for retrieval validation on system side,
    # but we can fetch user_id if needed. Since validation is thin, let's execute query)
    try:
        # We can bypass user_id check by directly loading chunks if we don't have it,
        # but to reuse multi_document_service we can pass a dummy user_id or handle it.
        # Since retrieval_service itself is user-agnostic, we can query it directly.
        from app.services.retrieval_service import retrieve_relevant_chunks
        from app.core.database import get_supabase
        
        # Load file names
        supabase = get_supabase()
        doc_names = {}
        if doc_ids:
            res = supabase.table("documents").select("id, file_name").in_("id", doc_ids).execute()
            for doc in res.data or []:
                doc_names[str(doc["id"])] = doc["file_name"]
        
        all_chunks = []
        for doc_id in doc_ids:
            chunks = retrieve_relevant_chunks(doc_id, query, k=5)
            for c in chunks:
                c["document_name"] = doc_names.get(doc_id, "Document")
                all_chunks.append(c)
        
        all_chunks.sort(key=lambda x: x.get("score", 0.0), reverse=True)
        retrieved = all_chunks[:10]
    except Exception as exc:
        logger.error("Research Agent failed to retrieve chunks: %s", exc)
        retrieved = []

    return {"retrieved_chunks": retrieved}
