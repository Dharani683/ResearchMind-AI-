import logging
from app.core.database import get_supabase
from app.core.llm import generate_llm_response
from app.services.citation_service import calculate_confidence, format_citations
from app.core.json_helper import safe_parse_gemini_json

logger = logging.getLogger(__name__)

_RESEARCH_FALLBACK = {
    "executive_summary": "",
    "key_findings": [],
    "important_concepts": [],
    "technical_insights": [],
    "action_items": [],
}

def generate_research_report(document_id: str, user_id: str) -> dict:
    """
    Analyzes document chunks, retrieves important context, calls Gemini to generate
    a structured research report, and persists it in Supabase.
    """
    logger.info("Generating research report for document %s", document_id)
    supabase = get_supabase()

    # Verify ownership
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", user_id)
            .execute()
        )
        if not doc_check.data:
            raise ValueError("Document not found or access denied.")
    except ValueError:
        raise
    except Exception as exc:
        logger.error("Failed to verify document ownership: %s", exc)
        raise ValueError("Database validation error.") from exc

    # 1. Fetch document chunks
    try:
        chunks_res = (
            supabase.table("document_chunks")
            .select("id, page_number, chunk_index, chunk_text")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .limit(15)  # Fetch up to 15 key chunks to fit context limits comfortably
            .execute()
        )
        chunks = chunks_res.data
    except Exception as exc:
        logger.error("Failed to retrieve chunks for document %s: %s", document_id, exc)
        raise ValueError(f"Retrieval failure: {str(exc)}") from exc

    if not chunks:
        raise ValueError("No chunks found or document not indexed.")

    # 2. Format context with source indexes
    context_lines = []
    for c in chunks:
        context_lines.append(
            f"[Source Reference: Page {c['page_number']}, Chunk Index {c['chunk_index']}]\n{c['chunk_text']}"
        )
    context_str = "\n\n".join(context_lines)

    # 3. Create prompt requesting JSON output
    prompt = (
        "You are an expert Research Agent analyzing a scientific/technical document.\n\n"
        "Analyze the provided document context below and generate a structured research report in JSON format.\n\n"
        "CONTEXT:\n"
        f"{context_str}\n\n"
        "INSTRUCTIONS:\n"
        "Output ONLY a raw JSON object matching the exact structure below. Do not include markdown code block syntax (like ```json). Just the raw JSON.\n"
        "Ensure all strings are valid and escape special characters correctly.\n\n"
        "REQUIRED JSON STRUCTURE:\n"
        "{\n"
        '  "executive_summary": "Provide a 1-paragraph high-level summary, followed by a detailed 5-paragraph deep-dive summary.",\n'
        '  "key_findings": [\n'
        '    "Finding 1 (must list at least 10 critical findings)...",\n'
        "    ...\n"
        "  ],\n"
        '  "important_concepts": [\n'
        "    {\n"
        '      "concept_name": "Name of concept",\n'
        '      "explanation": "Brief clear explanation",\n'
        '      "source": "Page X, Chunk Y"\n'
        "    }\n"
        "  ],\n"
        '  "technical_insights": [\n'
        '    "Architecture details found in text...",\n'
        '    "Methodologies used...",\n'
        '    "Algorithms / Frameworks referenced..."\n'
        "  ],\n"
        '  "action_items": [\n'
        '    "Recommended next step 1 for readers...",\n'
        '    "Recommended next step 2..."\n'
        "  ]\n"
        "}\n"
    )

    # 4. Generate Gemini response
    try:
        response_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Failed to call LLM for research report: %s", exc)
        raise ValueError(f"LLM generation failure: {str(exc)}") from exc

    report_data = safe_parse_gemini_json(response_text, fallback_structure=dict(_RESEARCH_FALLBACK))
    if not report_data.get("executive_summary"):
        # Populate raw text into summary field on fallback
        report_data["executive_summary"] = response_text
        logger.warning("Research report used fallback structure due to JSON parse failure.")

    # 5. Build source citations list and calculate confidence score
    sources_list = []
    for c in chunks:
        sources_list.append({
            "page_number": int(c["page_number"]),
            "chunk_index": int(c["chunk_index"]),
            "score": 0.90  # Reference score for general context
        })
    
    formatted_sources = format_citations(sources_list)
    confidence = calculate_confidence(sources_list)

    # Add sources and confidence to the report data
    report_data["sources"] = formatted_sources
    report_data["confidence"] = confidence

    # 6. Save in Supabase
    try:
        db_data = {
            "user_id": user_id,
            "document_id": document_id,
            "report_type": "research",
            "content": report_data
        }
        supabase.table("research_reports").insert(db_data).execute()
    except Exception as exc:
        logger.error("Failed to store research report: %s", exc)

    return report_data
