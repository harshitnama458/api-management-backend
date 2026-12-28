from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class APIKey(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_id: Annotated[UUID, Field(...)]
    key_hash: Annotated[str, Field(...)]
    key_prefix: Annotated[str, Field(...)]
    name: Annotated[str, Field(max_length=25)]
    status: Annotated[Literal["active", "revoked"], Field(default="active")]
    monthly_limit: Annotated[int, Field(default=1000, ge=0)]
    expires_at: Annotated[datetime | None, Field(default=None)]
    
    
class APIKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: UUID
    key_prefix: str
    name: str
    status: Literal["active", "revoked"]
    monthly_limit: int
    expires_at: datetime | None = None
    created_at: datetime