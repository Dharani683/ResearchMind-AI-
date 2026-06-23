import time
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_supabase
from app.core.security import get_current_user
from app.agents.graph import compiled_graph
from app.agents.supervisor_agent import supervisor_decision
from app.services.multi_document_service import verify_and_get_documents
from app.services.citation_service import calculate_confidence
from app.models.agent import AgentResearchRequest, AgentResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])

def run_agent_execution(document_ids: List[str], query: str, user_id: str, task_type: str) -> dict:
    """
    Validates files, initializes LangGraph State, executes workflow,
    persists run in database, and returns formatted result.
    """
    # 1. Verify ownership and indexing
    try:
        verify_and_get_documents(document_ids, user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    start_time = time.time()
    
    # 2. Setup initial state
    initial_state = {
        "user_id": user_id,
        "query": query,
        "document_ids": document_ids,
        "retrieved_chunks": [],
        "summary": "",
        "citations": [],
        "notes": [],
        "questions": [],
        "report": "",
        "presentation": "",
        "final_response": ""
    }

    # 3. Execute LangGraph
    try:
        output_state = compiled_graph.invoke(initial_state)
    except Exception as exc:
        logger.exception("LangGraph workflow execution failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent workflow error: {str(exc)}"
        )

    execution_time = round(time.time() - start_time, 3)

    # 4. Synthesize final target details
    answer = output_state.get("final_response", "")
    citations = output_state.get("citations", [])
    confidence = calculate_confidence(citations)

    # Reconstruct workflow steps trace for display
    target_node = supervisor_decision(initial_state)
    if target_node == "research":
        workflow_steps = ["supervisor", "research", "composer"]
    else:
        workflow_steps = ["supervisor", "research", target_node, "citation", "composer"]

    # 5. Persist run log in database
    run_output = {
        "answer": answer,
        "confidence": confidence,
        "sources": citations,
        "workflow_steps": workflow_steps
    }
    
    try:
        supabase = get_supabase()
        supabase.table("agent_runs").insert({
            "user_id": user_id,
            "agent_name": f"{target_node.capitalize()}Agent",
            "task_type": task_type,
            "input": {"document_ids": document_ids, "query": query},
            "output": run_output,
            "execution_time": execution_time
        }).execute()
    except Exception as db_exc:
        logger.error("Failed to write agent run log to database: %s", db_exc)

    return run_output

@router.post("/research", response_model=AgentResponse)
def agent_research(
    payload: AgentResearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Run multi-agent RAG search and comprehensive research.
    """
    res = run_agent_execution(payload.document_ids, payload.query, current_user["id"], "research")
    return AgentResponse(**res)

@router.post("/report", response_model=AgentResponse)
def agent_report(
    payload: AgentResearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate research report through multi-agent orchestration.
    """
    query = f"generate report: {payload.query}"
    res = run_agent_execution(payload.document_ids, query, current_user["id"], "report")
    return AgentResponse(**res)

@router.post("/presentation", response_model=AgentResponse)
def agent_presentation(
    payload: AgentResearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate slideshow outline via multi-agent orchestration.
    """
    query = f"generate presentation layout: {payload.query}"
    res = run_agent_execution(payload.document_ids, query, current_user["id"], "presentation")
    return AgentResponse(**res)

@router.post("/notes", response_model=AgentResponse)
def agent_notes(
    payload: AgentResearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate study revision notes via multi-agent orchestration.
    """
    query = f"generate study notes: {payload.query}"
    res = run_agent_execution(payload.document_ids, query, current_user["id"], "notes")
    return AgentResponse(**res)

@router.post("/questions", response_model=AgentResponse)
def agent_questions(
    payload: AgentResearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate interview preparation drills via multi-agent orchestration.
    """
    query = f"generate interview questions: {payload.query}"
    res = run_agent_execution(payload.document_ids, query, current_user["id"], "questions")
    return AgentResponse(**res)
