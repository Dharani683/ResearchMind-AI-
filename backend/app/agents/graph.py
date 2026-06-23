import logging
from langgraph.graph import StateGraph, END
from app.agents.state import ResearchState
from app.agents.supervisor_agent import supervisor_decision
from app.agents.research_agent import run_research_agent
from app.agents.summary_agent import run_summary_agent
from app.agents.citation_agent import run_citation_agent
from app.agents.notes_agent import run_notes_agent
from app.agents.question_agent import run_question_agent
from app.agents.report_agent import run_report_agent
from app.agents.presentation_agent import run_presentation_agent

logger = logging.getLogger(__name__)

# Dummy supervisor node that simply passes state forward
def run_supervisor_node(state: ResearchState) -> dict:
    logger.info("Supervisor Node starting execution plan routing...")
    return {}

# Final response composer node
def run_composer_node(state: ResearchState) -> dict:
    logger.info("Final Composer Node synthesizing outputs...")
    summary = state.get("summary", "")
    report = state.get("report", "")
    presentation = state.get("presentation", "")
    notes = state.get("notes", [])
    questions = state.get("questions", [])
    
    response_parts = []
    
    if summary:
        response_parts.append(f"### Summary:\n{summary}")
    if report:
        response_parts.append(f"### Research Report:\n{report}")
    if presentation:
        response_parts.append(f"### Slide Presentation Outline:\n{presentation}")
    if notes:
        notes_str = "\n".join(notes)
        response_parts.append(f"### Study Notes:\n{notes_str}")
    if questions:
        q_str = "\n".join([f"- {q.get('question')}" for q in questions if q.get('question')])
        if q_str:
            response_parts.append(f"### Questions:\n{q_str}")

    final_resp = "\n\n".join(response_parts)
    if not final_resp:
        final_resp = "Research task completed with no specific outputs."

    return {"final_response": final_resp}

# Build LangGraph State Graph
workflow = StateGraph(ResearchState)

# Add Nodes
workflow.add_node("supervisor", run_supervisor_node)
workflow.add_node("research", run_research_agent)
workflow.add_node("summary", run_summary_agent)
workflow.add_node("citation", run_citation_agent)
workflow.add_node("notes", run_notes_agent)
workflow.add_node("question", run_question_agent)
workflow.add_node("report", run_report_agent)
workflow.add_node("presentation", run_presentation_agent)
workflow.add_node("composer", run_composer_node)

# Set Entry Point
workflow.set_entry_point("supervisor")

# Define Router / Conditional Edge
workflow.add_conditional_edges(
    "supervisor",
    supervisor_decision,
    {
        "research": "research",
        "summary": "research",
        "notes": "research",
        "question": "research",
        "report": "research",
        "presentation": "research"
    }
)

# Connect nodes sequentially based on decision:
# Research goes to either summary, notes, question, report, or presentation depending on query:
def research_router(state: ResearchState) -> str:
    # After research, direct to target agent determined by supervisor
    return supervisor_decision(state)

workflow.add_conditional_edges(
    "research",
    research_router,
    {
        "research": "composer", # If general query, route directly to final response composer
        "summary": "summary",
        "notes": "notes",
        "question": "question",
        "report": "report",
        "presentation": "presentation"
    }
)

# Summary and others route to Citation Agent before Composer
workflow.add_edge("summary", "citation")
workflow.add_edge("notes", "citation")
workflow.add_edge("question", "citation")
workflow.add_edge("report", "citation")
workflow.add_edge("presentation", "citation")

# Citation goes to Composer
workflow.add_edge("citation", "composer")

# Composer ends the graph execution
workflow.add_edge("composer", END)

# Compile Graph
compiled_graph = workflow.compile()
