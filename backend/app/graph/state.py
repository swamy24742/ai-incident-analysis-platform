from typing import TypedDict,Optional,List,Dict,Any

class GraphState(TypedDict):
    raw_log : dict
    parsed : Optional[dict]
    root_cause : Optional[dict]
    fixes : Optional[dict]
    attempts : int
    llm_used: str
    similar_incidents: List[Dict[str, Any]]
    job_id: str