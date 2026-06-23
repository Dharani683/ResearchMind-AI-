import logging
from app.agents.state import ResearchState

logger = logging.getLogger(__name__)

def supervisor_decision(state: ResearchState) -> str:
    """
    Analyzes the user query and decides which agent workflow to execute.
    Returns the name of the next node/agent.
    """
    query = state.get("query", "").lower()
    logger.info("Supervisor Agent analyzing user request: '%s'", query)
    
    if "ppt" in query or "presentation" in query or "slide" in query:
        logger.info("Routing user request to Presentation Agent workflow.")
        return "presentation"
        
    if "report" in query or "compile" in query:
        logger.info("Routing user request to Report Agent workflow.")
        return "report"
        
    if "notes" in query or "revision" in query or "takeaway" in query:
        logger.info("Routing user request to Notes Agent workflow.")
        return "notes"
        
    if "question" in query or "interview" in query or "quiz" in query:
        logger.info("Routing user request to Question Agent workflow.")
        return "question"
        
    if "summary" in query or "summarize" in query:
        logger.info("Routing user request to Summary Agent workflow.")
        return "summary"

    logger.info("Defaulting to standard Research Agent workflow.")
    return "research"
