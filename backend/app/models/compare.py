from pydantic import BaseModel

class CompareRequest(BaseModel):
    file_a_id: str
    file_b_id: str