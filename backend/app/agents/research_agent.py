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
    user_id = state.get("user_id")
    
    try:
        from app.services.retrieval_service import retrieve_relevant_chunks
        from app.core.database import get_supabase
        
        # Load file names and verify ownership
        supabase = get_supabase()
        doc_names = {}
        if doc_ids and user_id:
            res = supabase.table("documents").select("id, file_name").in_("id", doc_ids).eq("user_id", user_id).execute()
            for doc in res.data or []:
                doc_names[str(doc["id"])] = doc["file_name"]
        
        all_chunks = []
        for doc_id in doc_ids:
            if doc_id not in doc_names:
                logger.warning("Agent query: document %s skipped due to unauthorized access or missing index.", doc_id)
                continue
            chunks = retrieve_relevant_chunks(doc_id, query, k=5)
            for c in chunks:
                c["document_name"] = doc_names[doc_id]
                all_chunks.append(c)
        
        all_chunks.sort(key=lambda x: x.get("score", 0.0), reverse=True)
        retrieved = all_chunks[:10]
    except Exception as exc:
        logger.error("Research Agent failed to retrieve chunks: %s", exc)
        retrieved = []

    return {"retrieved_chunks": retrieved}
