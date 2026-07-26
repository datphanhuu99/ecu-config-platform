
from pydantic import BaseModel


class CommandFormRequest(BaseModel):
    name: str
    cmd: int
    payload: dict
    description: str | None = None

class SendRequest(BaseModel):
    payload: dict[str, str]
