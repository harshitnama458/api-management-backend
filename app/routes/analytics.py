from uuid import UUID

from fastapi import APIRouter , Depends

from app.Schemas.analytics_schemas import AnalyticsSummaryResponse , KeyAnalyticsResponse , UsageHistoryResponse
from app.database import get_db
from app.Auth.authentication import get_current_user
from app.models.analytics_functions import get_user_analytics_summary , get_key_analytics_summary , get_key_usage_history

from sqlalchemy.ext.asyncio import AsyncSession


router = APIRouter(prefix = "/analytics",
                   tags = ["Analytics"]               
                   )



@router.get("/summary",
            summary = "Total requests and remaining quota",
            response_model = AnalyticsSummaryResponse
            )
async def get_summary(
    user :  dict = Depends(get_current_user),
    session : AsyncSession = Depends(get_db),
) : 
    
    summary : AnalyticsSummaryResponse = await get_user_analytics_summary(session , user.get("email"))

    return summary



@router.get("/keys/{key_id}",
            summary = "usage of a particular key",
            response_model = KeyAnalyticsResponse
            )
async def get_key_analytics(
    key_id : UUID,
    user : dict  = Depends(get_current_user),
    session : AsyncSession = Depends(get_db)
) :
    
    key_summary : KeyAnalyticsResponse = await get_key_analytics_summary(session , user.get("email") , key_id)
    
    return key_summary


@router.get("/history",
            summary = "recent_request_history",
            response_model = UsageHistoryResponse
            )
async def get_usage_history(
    user : dict = Depends(get_current_user),
    session : AsyncSession = Depends(get_db)
) :
    
    key_usage_history : UsageHistoryResponse = await get_key_usage_history(session,user.get("email"))
    
    return key_usage_history