from pydantic import BaseModel

class LogSchema(BaseModel):
    type : str
    service : str
    level : str
    message : str

    