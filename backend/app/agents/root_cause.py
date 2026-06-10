from backend.app.agents.parser import ParserData
from pydantic import BaseModel

class RootCauseData(BaseModel):
    probable_cause: str
    confidence: float
    recommendation: str

def analyze_root_cause(parsed: ParserData) -> RootCauseData:

    category = parsed.category
    team = parsed.team

    if category == "validation_error":
        if team == "payment":
            return RootCauseData(
                probable_cause="Invalid data format in payment service",
                confidence=0.9,
                recommendation="Validate card number, expiry, CVV fields in incoming request payload."
            )
        elif team == "auth":
            return RootCauseData(
                probable_cause="Invalid format in auth service",
                confidence=0.9,
                recommendation="Validate login credentials format or token structure."
            )
        elif team == "orders":
            return RootCauseData(
                probable_cause="Invalid data format in orders service",
                confidence=0.9,
                recommendation="Validate order items, quantities and shipping address fields."
            )
        elif team == "notifications":
            return RootCauseData(
                probable_cause="Invalid data format in notifications service",
                confidence=0.9,
                recommendation="Validate email/phone formats in notification payload."
            )
    elif category == "timeout_error":
        if team == "payment":
            return RootCauseData(
                probable_cause="Request timeout in payment service",
                confidence=0.8,
                recommendation="Check external payment gateway latency and increase retry/backoff."
            )
        elif team == "auth":
            return RootCauseData(
                probable_cause="Request timeout in auth service",
                confidence=0.8,
                recommendation="Check identity provider latency or local identity database."
            )
        elif team == "orders":
            return RootCauseData(
                probable_cause="Request timeout in orders service",
                confidence=0.8,
                recommendation="Check downstream dependencies required to process the order."
            )
        elif team == "notifications":
            return RootCauseData(
                probable_cause="Request timeout in notifications service",
                confidence=0.8,
                recommendation="Check external email/SMS provider latency."
            )
            
    elif category == "database_error":
        if team == "payment":
            return RootCauseData(
                probable_cause="Database error in payment service",
                confidence=0.7,
                recommendation="Check database connection pool exhaustion or slow queries."
            )
        elif team == "auth":
            return RootCauseData(
                probable_cause="Database error in auth service",
                confidence=0.7,
                recommendation="Check auth database connectivity and user session lookups."
            )
        elif team == "orders":
            return RootCauseData(
                probable_cause="Database error in orders service",
                confidence=0.7,
                recommendation="Check orders database connectivity and transaction locks."
            )
        elif team == "notifications":
            return RootCauseData(
                probable_cause="Database error in notifications service",
                confidence=0.7,
                recommendation="Check notification logs database connectivity."
            )
            
    elif category == "auth_error":
        if team == "payment":
            return RootCauseData(
                probable_cause="Authentication error in payment service",
                confidence=0.6,
                recommendation="Check API keys, tokens, and OAuth scopes for payment service."
            )
        elif team == "auth":
            return RootCauseData(
                probable_cause="Authentication error in auth service",
                confidence=0.6,
                recommendation="Check SSO configuration or token issuance logic."
            )
        elif team == "orders":
            return RootCauseData(
                probable_cause="Authentication error in orders service",
                confidence=0.6,
                recommendation="Verify user permissions and token validity for placing orders."
            )
        elif team == "notifications":
            return RootCauseData(
                probable_cause="Authentication error in notifications service",
                confidence=0.6,
                recommendation="Verify service credentials used to dispatch notifications."
            )

    return RootCauseData(
        probable_cause=f"Unknown error in {team} service",
        confidence=0.5,
        recommendation="Inspect raw logs, stack trace, and recent deployments for unidentified failure pattern."
    )


