import logging
from app.agents.state import ResearchState
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def run_report_agent(state: ResearchState) -> dict:
    """
    Report Agent: Formulates a structured research report.
    """
    logger.info("Executing Report Agent node...")
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"report": "No context available to compile report."}
        
    context_str = "\n".join([c.get("chunk_text", "") for c in chunks])
    prompt = (
        "Generate a structured research and technical report based on the following text.\n"
        "Include Title, Summary, Methodology, Technical Insights, and Key Findings:\n\n"
        f"{context_str}\n"
    )
    
    try:
        report_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.error("Report Agent LLM run failed: %s", exc)
        report_text = "Failed to compile report."
        
    return {"report": report_text}
