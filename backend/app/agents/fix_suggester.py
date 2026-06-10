from backend.app.agents.parser import ParserData
from backend.app.agents.root_cause import RootCauseData
from pydantic import BaseModel

class FixSuggestionData(BaseModel):
    fixes: list[str]
    priority: str
    estimated_effort: str

def get_priority(parsed: ParserData) -> str:
    severity_level = parsed.severity.lower()
    
    if severity_level in ["critical", "fatal"]:
        return "high"
    elif severity_level == "error":
        if parsed.team in ["payment", "auth"] and parsed.category in ["database_error", "timeout_error"]:
            return "high"
        else:
            return "medium"
    elif severity_level == "warning":
        return "medium" if parsed.team in ["payment", "auth"] else "low"
    else:
        return "low"

def suggest_fixes(parsed: ParserData, root_cause: RootCauseData) -> FixSuggestionData:
    
    fixes = [root_cause.recommendation]
    
    if parsed.category == "validation_error":
        if parsed.team == "payment":
            fixes.append("Ensure proper error messages are returned for invalid fields.")
        elif parsed.team == "auth":
            fixes.append("Ensure proper error messages are returned for invalid credentials.")
        elif parsed.team == "orders":
            fixes.append("Ensure proper error messages are returned for invalid order data.")
        elif parsed.team == "notifications":
            fixes.append("Ensure proper error messages are returned for invalid notification data.")
        else:
            fixes.append("Ensure proper error messages are returned for invalid data.")
        effort = "1-2h"
        
    elif parsed.category == "timeout_error":
        fixes.append(["Increase timeout threshold", "Add retries", "Add circuit breaker", "Check downstream latency."])
        effort = "2-4h"
        
    elif parsed.category == "database_error":
        fixes.append("Optimize database queries and add indexes.")
        effort = "2-4h"
        
    elif parsed.category == "auth_error":
        fixes.append(f"Audit security permissions and configuration for {parsed.team} service.")
        effort = "1-3h"
        
    else:
        fixes.append("Implement detailed tracing and metrics for better visibility.")
        effort = "unknown"
        
    priority = get_priority(parsed)
    
    return FixSuggestionData(
        fixes=fixes,
        priority=priority,
        estimated_effort=effort
    )