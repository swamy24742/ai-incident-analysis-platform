from pydantic import BaseModel
from backend.app.models.log_schema import LogSchema

class ParserData(BaseModel):
    category : str
    severity : str
    team : str
    summary:str

def parse_log(log:LogSchema) -> ParserData:
    message = log.message.lower()
    if "validation" in message:
        category = "validation_error"
    elif "timeout" in message:
        category = "timeout_error"
    elif "database" in message:
        category = "database_error"
    elif "unauthorized" in message:
        category = "auth_error"
    else:
        category = "unknown_error"

    return ParserData(
        category = category,
        severity = log.level,
        team = log.service,
        summary = log.message
    )