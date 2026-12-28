from pydantic import BaseModel , ConfigDict 

from uuid import UUID
from datetime import datetime

class APIUsageRequest(BaseModel):
    model_config = ConfigDict(extra = "ignore" , from_attributes = True)
    
    api_key_id : UUID
    endpoint : str
    http_status : int
    response_time_ms : float
