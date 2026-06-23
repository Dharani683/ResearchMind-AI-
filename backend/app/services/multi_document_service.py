import logging
from typing import List, Dict, Any
from app.core.database import get_supabase
from app.core.llm import generate_llm_response
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.citation_service import calculate_confidence, format_citations

logger = logging.getLogger(__name__)

def verify_and_get_documents(document_ids: List[str], user_id: str) -> Dict[str, str]:
    """
    Verifies that all documents exist, belong to the user, and are indexed.
    Returns a mapping of document_id -> file_name.
    """
    if not document_ids or len(document_ids) < 2:
        raise ValueError("At least 2 documents must be selected.")
    if len(document_ids) > 5:
        raise ValueError("A maximum of 5 documents can be selected for multi-document operations.")

    supabase = get_supabase()
    try:
        res = (
            supabase.table("documents")
            .select("id, file_name, status, user_id")
            .in_("id", document_ids)
            .execute()
        )
        docs = res.data or []
    except Exception as exc:
        logger.error("Failed to query documents: %s", exc)
        raise ValueError("Database validation error.") from exc

    if len(docs) != len(document_ids):
        raise ValueError("One or more selected documents do not exist or were deleted.")

    doc_names = {}
    for doc in docs:
        if str(doc["user_id"]) != str(user_id):
            raise ValueError(f"Unauthorized access to document: {doc['file_name']}")
        if doc["status"] != "indexed":
            raise ValueError(f"Document must be indexed first: {doc['file_name']}")
        doc_names[str(doc["id"])] = doc["file_name"]

    return doc_names

def perform_multi_document_search(document_ids: List[str], query: str, user_id: str, k: int = 5) -> List[Dict[str, Any]]:
    """
    Searches across multiple documents, retrieves relevant chunks from each,
    merges them, and sorts by score descending.
    """
    doc_names = verify_and_get_documents(document_ids, user_id)
    
    all_chunks = []
    for doc_id in document_ids:
        try:
            chunks = retrieve_relevant_chunks(doc_id, query, k=k)
            for c in chunks:
                c["document_name"] = doc_names[doc_id]
                all_chunks.append(c)
        except Exception as exc:
            logger.error("Failed retrieval for doc %s: %s", doc_id, exc)

    # Sort merged chunks by relevance score descending
    all_chunks.sort(key=lambda x: x.get("score", 0.0), reverse=True)
    return all_chunks

def perform_multi_document_ask(document_ids: List[str], question: str, user_id: str) -> Dict[str, Any]:
    """
    Retrieves merged context across multiple documents, runs RAG QA via Gemini,
    saves the session, and returns the response with document-level citations.
    """
    # 1. Retrieve and merge top relevant chunks across all selected documents
    merged_chunks = perform_multi_document_search(document_ids, question, user_id, k=4)
    if not merged_chunks:
        return {
            "answer": "I could not find that information in any of the selected documents.",
            "confidence": 0.0,
            "sources": []
        }

    # Keep top 8 chunks overall to fit in context window comfortably
    top_chunks = merged_chunks[:8]

    # 2. Format context with document names and page numbers
    context_parts = []
    for c in top_chunks:
        context_parts.append(
            f"[Document: {c['document_name']}, Page {c['page_number']}]: {c['chunk_text']}"
        )
    context_str = "\n\n".join(context_parts)

    # 3. Create prompt
    prompt = (
        "You are an expert research assistant capable of cross-document synthesis.\n\n"
        "Answer the question using ONLY the provided multi-document context below.\n"
        "State which document and page you found the information in.\n\n"
        "If the information is not present, say:\n"
        "\"I could not find that information in the uploaded documents.\"\n\n"
        f"Context:\n{context_str}\n\n"
        f"Question:\n{question}\n\n"
        "Answer:"
    )

    # 4. Query LLM
    try:
        answer = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Gemini Multi-Doc RAG call failed: %s", exc)
        raise ValueError(f"Gemini API failure: {str(exc)}") from exc

    # 5. Format sources and calculate confidence
    sources = []
    for c in top_chunks:
        sources.append({
            "document_id": c.get("document_id", ""),
            "document_name": c.get("document_name", ""),
            "page_number": int(c.get("page_number", 0)),
            "chunk_index": int(c.get("chunk_index", 0)),
            "score": float(c.get("score", 0.0))
        })
    
    # De-duplicate sources
    seen = {}
    for s in sources:
        key = (s["document_id"], s["page_number"], s["chunk_index"])
        if key not in seen or s["score"] > seen[key]["score"]:
            seen[key] = s
    deduped_sources = list(seen.values())
    deduped_sources.sort(key=lambda x: x["score"], reverse=True)

    confidence = calculate_confidence(deduped_sources)

    result = {
        "answer": answer,
        "confidence": confidence,
        "sources": deduped_sources
    }

    # 6. Save session in database
    try:
        supabase = get_supabase()
        supabase.table("multi_document_sessions").insert({
            "user_id": user_id,
            "document_ids": document_ids,
            "session_type": "multi-ask",
            "query": question,
            "result": result
        }).execute()
    except Exception as exc:
        logger.error("Failed to store multi-document session: %s", exc)

    return result
