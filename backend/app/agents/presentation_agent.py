import logging
from app.agents.state import ResearchState
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def run_presentation_agent(state: ResearchState) -> dict:
    """
    Presentation Agent: Decides slide layout structures and contents.
    """
    logger.info("Executing Presentation Agent node...")
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"presentation": "No content available to compile presentation."}
        
    context_str = "\n".join([c.get("chunk_text", "") for c in chunks])
    prompt = (
        "Generate a PowerPoint presentation slide outline based on the following text.\n"
        "Output slide titles and slide content bullets for a comprehensive presentation:\n\n"
        f"{context_str}\n"
    )
    
    try:
        presentation_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.error("Presentation Agent LLM run failed: %s", exc)
        presentation_text = "Failed to compile presentation slide outline."
        
    return {"presentation": presentation_text}
