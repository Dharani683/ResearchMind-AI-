import logging
from app.agents.state import ResearchState
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def run_question_agent(state: ResearchState) -> dict:
    """
    Question Agent: Generates interview questions, quizzes, and discussion topics.
    """
    logger.info("Executing Question Agent node...")
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"questions": []}
        
    context_str = "\n".join([c.get("chunk_text", "") for c in chunks])
    prompt = (
        "Generate a series of interview, quiz, and discussion questions based on the following text.\n"
        "Provide Beginner, Intermediate, and Advanced questions with answers and source page references.\n\n"
        f"Context:\n{context_str}\n"
    )
    
    try:
        response = generate_llm_response(prompt)
        # Parse into a simple structured list of strings/objects
        questions = [{"level": "General", "question": response, "answer": "", "source": ""}]
    except Exception as exc:
        logger.error("Question Agent LLM call failed: %s", exc)
        questions = []
        
    return {"questions": questions}
