import logging
from typing import List, Dict, Any
from app.core.database import get_supabase
from app.core.llm import generate_llm_response
from app.services.multi_document_service import verify_and_get_documents
from app.services.citation_service import calculate_confidence, format_citations
from app.core.json_helper import safe_parse_gemini_json

logger = logging.getLogger(__name__)

_COMPARE_FALLBACK = {
    "common_themes": [],
    "differences": [],
    "unique_points": [],
    "summary": "",
}

_MULTI_SUMMARY_FALLBACK = {
    "combined_summary": "",
    "key_findings": [],
    "technical_insights": [],
}

def get_representative_context(document_ids: List[str], doc_names: Dict[str, str]) -> str:
    """
    Fetches the first 8 chunks of each document and formats them into a single context string.
    """
    supabase = get_supabase()
    context_blocks = []
    
    for doc_id in document_ids:
        doc_name = doc_names[doc_id]
        try:
            chunks_res = (
                supabase.table("document_chunks")
                .select("page_number, chunk_index, chunk_text")
                .eq("document_id", doc_id)
                .order("chunk_index", desc=False)
                .limit(8)
                .execute()
            )
            for c in chunks_res.data or []:
                context_blocks.append(
                    f"[Document: {doc_name}, Page {c['page_number']}, Chunk {c['chunk_index']}]:\n{c['chunk_text']}"
                )
        except Exception as exc:
            logger.error("Failed to load chunks for doc %s in comparison: %s", doc_id, exc)

    return "\n\n".join(context_blocks)

def compare_documents(document_ids: List[str], user_id: str) -> Dict[str, Any]:
    """
    Compares two or more documents to extract common themes, differences,
    unique points, and a general summary.
    """
    doc_names = verify_and_get_documents(document_ids, user_id)
    context_str = get_representative_context(document_ids, doc_names)
    
    if not context_str:
        raise ValueError("Could not load document text for comparison.")

    prompt = (
        "You are an expert research analyst conducting a comparative literature review.\n\n"
        "Compare the following documents based on the provided text chunks.\n\n"
        "CONTEXT:\n"
        f"{context_str}\n\n"
        "INSTRUCTIONS:\n"
        "Output ONLY a raw JSON object matching the exact structure below. Do not include markdown code block tags.\n\n"
        "REQUIRED JSON STRUCTURE:\n"
        "{\n"
        '  "common_themes": [\n'
        '    "Theme 1 shared across documents (reference Page numbers/docs)...",\n'
        '    "Theme 2..."\n'
        "  ],\n"
        '  "differences": [\n'
        '    "Difference 1: Document A states X, whereas Document B states Y...",\n'
        '    "Difference 2..."\n'
        "  ],\n"
        '  "unique_points": [\n'
        '    "Unique Point 1: Only found in Document A (details)...",\n'
        '    "Unique Point 2: Only found in Document B (details)..."\n'
        "  ],\n"
        '  "summary": "Provide a thorough comparative synthesis summary paragraph."\n'
        "}\n"
    )

    try:
        response_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Failed to call LLM for document comparison: %s", exc)
        raise ValueError(f"LLM generation failure: {str(exc)}") from exc

    comparison_result = safe_parse_gemini_json(response_text, fallback_structure=dict(_COMPARE_FALLBACK))
    if not comparison_result.get("summary"):
        comparison_result["summary"] = response_text
        logger.warning("Document comparison used fallback structure due to JSON parse failure.")

    # Add general sources list
    sources = []
    for doc_id in document_ids:
        sources.append({
            "document_id": doc_id,
            "document_name": doc_names[doc_id],
            "page_number": 1,
            "chunk_index": 0,
            "score": 0.90
        })
    comparison_result["sources"] = sources

    # Save session
    try:
        supabase = get_supabase()
        supabase.table("multi_document_sessions").insert({
            "user_id": user_id,
            "document_ids": document_ids,
            "session_type": "compare",
            "result": comparison_result
        }).execute()
    except Exception as exc:
        logger.error("Failed to store compare session: %s", exc)

    return comparison_result

def generate_multi_document_summary(document_ids: List[str], user_id: str) -> Dict[str, Any]:
    """
    Generates a combined research summary, key findings, and technical insights across selected documents.
    """
    doc_names = verify_and_get_documents(document_ids, user_id)
    context_str = get_representative_context(document_ids, doc_names)
    
    if not context_str:
        raise ValueError("Could not load document text for summary.")

    prompt = (
        "You are an expert research analyst compiling a combined report.\n\n"
        "Generate a combined summary report for the following documents based on their context.\n\n"
        "CONTEXT:\n"
        f"{context_str}\n\n"
        "INSTRUCTIONS:\n"
        "Output ONLY a raw JSON object matching the exact structure below. Do not include markdown decorations.\n\n"
        "REQUIRED JSON STRUCTURE:\n"
        "{\n"
        '  "combined_summary": "Provide a 2-3 paragraph synthesized summary of all documents.",\n'
        '  "key_findings": [\n'
        '    "Finding 1 with document citations...",\n'
        '    "Finding 2..."\n'
        "  ],\n"
        '  "technical_insights": [\n'
        '    "Insight 1 (Architecture/methodology similarities)...",\n'
        '    "Insight 2..."\n'
        "  ]\n"
        "}\n"
    )

    try:
        response_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Failed to call LLM for multi-document summary: %s", exc)
        raise ValueError(f"LLM generation failure: {str(exc)}") from exc

    summary_result = safe_parse_gemini_json(response_text, fallback_structure=dict(_MULTI_SUMMARY_FALLBACK))
    if not summary_result.get("combined_summary"):
        summary_result["combined_summary"] = response_text
        logger.warning("Multi-document summary used fallback structure due to JSON parse failure.")

    # Add general sources list
    sources = []
    for doc_id in document_ids:
        sources.append({
            "document_id": doc_id,
            "document_name": doc_names[doc_id],
            "page_number": 1,
            "chunk_index": 0,
            "score": 0.90
        })
    summary_result["sources"] = sources

    # Save session
    try:
        supabase = get_supabase()
        supabase.table("multi_document_sessions").insert({
            "user_id": user_id,
            "document_ids": document_ids,
            "session_type": "multi-summary",
            "result": summary_result
        }).execute()
    except Exception as exc:
        logger.error("Failed to store multi-summary session: %s", exc)

    return summary_result
