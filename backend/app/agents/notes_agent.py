import logging
from app.agents.state import ResearchState
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def run_notes_agent(state: ResearchState) -> dict:
    """
    Notes Agent: Generates quick, detailed, and revision notes.
    """
    logger.info("Executing Notes Agent node...")
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"notes": ["No content available for notes."]}
        
    context_lines = []
    for c in chunks:
        context_lines.append(f"{c.get('chunk_text')}")
    context_str = "\n".join(context_lines)
    
    prompt = (
        "Generate a structured set of Study Notes (Quick, Detailed, and Revision) based on the following text:\n\n"
        f"{context_str}\n"
    )
    
    try:
        notes_text = generate_llm_response(prompt)
        notes = [n.strip() for n in notes_text.split("\n\n") if n.strip()]
    except Exception as exc:
        logger.error("Notes Agent LLM call failed: %s", exc)
        notes = ["Failed to generate study notes."]
        
    return {"notes": notes}
