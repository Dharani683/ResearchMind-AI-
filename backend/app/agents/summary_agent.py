import logging
from app.agents.state import ResearchState
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def run_summary_agent(state: ResearchState) -> dict:
    """
    Summary Agent: Summarizes the retrieved chunks.
    """
    logger.info("Executing Summary Agent node...")
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"summary": "No context available to summarize."}
        
    context_lines = []
    for c in chunks:
        context_lines.append(f"[Document: {c.get('document_name')}, Page {c.get('page_number')}]: {c.get('chunk_text')}")
    context_str = "\n\n".join(context_lines)
    
    prompt = (
        "Generate a structured Executive Summary and Detailed Summary of the following document context:\n\n"
        f"{context_str}\n\n"
        "Provide key findings in bullet format."
    )
    
    try:
        summary_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.error("Summary Agent LLM run failed: %s", exc)
        summary_text = "Failed to compile summary."
        
    return {"summary": summary_text}
