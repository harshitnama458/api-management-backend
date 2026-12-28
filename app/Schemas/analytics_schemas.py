from pydantic import BaseModel , ConfigDict
from uuid import UUID
from datetime import datetime

class AnalyticsSummaryResponse(BaseModel):
    
    total_keys: int
    active_keys: int
    requests_this_month: int
    total_monthly_limit: int
    remaining_quota: int
    avg_response_time_ms: float | None = None
    
class KeyAnalyticsResponse(BaseModel):
    key_id: UUID
    name: str
    key_prefix: str
    status: str
    requests_this_month: int
    monthly_limit: int
    remaining_quota: int
    failed_requests: int
    avg_response_time_ms: float | None = None
    last_used_at: datetime | None = None
    
class UsageHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    api_key_id: UUID
    key_name: str
    endpoint: str
    http_status: int
    response_time_ms: float
    created_at: datetime


class UsageHistoryResponse(BaseModel):
    count: int
    history: list[dict[int,UsageHistoryItem]]
    
class AdminUserItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    total_keys: int
    active_keys: int
    created_at: datetime


class AdminUsersResponse(BaseModel):
    total_users: int
    users: list[dict[int,AdminUserItem]]


class AdminUsageResponse(BaseModel):
    total_users: int
    total_keys: int
    active_keys: int
    total_requests_this_month: int
    successful_requests: int
    failed_requests: int
    avg_response_time_ms: float | None = None