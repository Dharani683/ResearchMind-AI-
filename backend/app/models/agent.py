from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class AgentResearchRequest(BaseModel):
    document_ids: List[str]
    query: str

class AgentResponse(BaseModel):
    answer: str
    confidence: float
    sources: List[Dict[str, Any]]
    workflow_steps: List[str]
