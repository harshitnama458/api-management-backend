from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select , func

from uuid import UUID
from datetime import datetime , timezone

from app.models.Users import Users , get_userid_by_email
from app.models.APIKeys import APIKeys , get_key_by_keyid
from app.models.APIUsage import APIUsage

from app.Schemas.analytics_schemas import AnalyticsSummaryResponse , KeyAnalyticsResponse , UsageHistoryResponse , UsageHistoryItem
from app.Schemas.analytics_schemas import AdminUsersResponse , AdminUserItem , AdminUsageResponse


async def get_user_analytics_summary (session : AsyncSession , email : str ) -> AnalyticsSummaryResponse :
    
    user_id : UUID = await get_userid_by_email(session,email)
    
    # keys Query which includes total_keys , active_keys and total_monthly_limit
    
    key_query = select(
        func.count(APIKeys.id).label("total_keys"),
        func.count(APIKeys.id).filter(APIKeys.status == "active").label("active_keys"),
        func.coalesce(func.sum(APIKeys.monthly_limit),0).label("total_monthly_limit")
    ).where(APIKeys.user_id == user_id)
    
    keys_row = (await session.execute(key_query)).one()
    
    
    # Aggregates from APIUsage includes requests_this_month , remaining_quota , avg_response_time_ms
    
    month_start = datetime.now(timezone.utc).replace(day = 1 , hour = 0 , minute = 0 ,second = 0 , microsecond = 0)
    
    usage_query = (
        select(
            func.count(APIUsage.id).filter(APIUsage.http_status == 200).label("requests_this_month"),
            func.avg(APIUsage.response_time_ms).label("avg_response_time_ms")
        )
        .join(APIKeys, APIUsage.api_key_id == APIKeys.id)
        .where(APIKeys.user_id == user_id , APIUsage.created_at >= month_start)
    )
    
    usage_row = (await session.execute(usage_query)).one()
    
    avg_res_ms = (round(float(usage_row.avg_response_time_ms ), 2) 
                  if usage_row.avg_response_time_ms is not None 
                  else None 
                )
    
    result = {
        "total_keys" : keys_row.total_keys,
        "active_keys" : keys_row.active_keys,
        "requests_this_month" : usage_row.requests_this_month,
        "total_monthly_limit" : keys_row.total_monthly_limit,
        "remaining_quota" : max(0,keys_row.total_monthly_limit - usage_row.requests_this_month),
        "avg_response_time_ms" : avg_res_ms
    }
    
    return AnalyticsSummaryResponse.model_validate(result)
    



async def get_key_analytics_summary (session : AsyncSession , email : str , key_id : UUID) -> KeyAnalyticsResponse : 
    

    api_key : APIKeys = await get_key_by_keyid(session,key_id,email)
    
    usage_query = (
        select(
            func.count(APIUsage.id).filter(APIUsage.http_status == 200).label("requests_this_month"),
            func.count(APIUsage.id).filter(APIUsage.http_status != 200).label("failed_requests"),
            func.avg(APIUsage.response_time_ms).label("avg_response_time_ms"),
            func.max(APIUsage.created_at).label("last_used_at")
        ).join(APIKeys , APIUsage.api_key_id == key_id)
    )
    
    usage_row = (await session.execute(usage_query)).one()
    
    avg_res_time =( round(float(usage_row.avg_response_time_ms),2) 
                   if usage_row.avg_response_time_ms is not None
                   else None
                   )
    
    result = {
        "key_id" : api_key.id,
        "name" : api_key.name,
        "key_prefix" : api_key.key_prefix,
        "status" : api_key.status,
        "requests_this_month" : usage_row.requests_this_month,
        "monthly_limit" : api_key.monthly_limit,
        "remaining_quota" : max(0,(api_key.monthly_limit - usage_row.requests_this_month)),
        "failed_requests" : usage_row.failed_requests,
        "avg_response_time_ms" : avg_res_time,
        "last_used_at" : usage_row.last_used_at
    }
    
    return KeyAnalyticsResponse.model_validate(result)



async def get_key_usage_history(session : AsyncSession , email : str) -> UsageHistoryResponse :
    
    user_id : UUID = await get_userid_by_email(session,email)
    
    query = (
        select(APIUsage,APIKeys.name)
        .join(APIKeys , APIUsage.api_key_id == APIKeys.id)
        .where(APIKeys.user_id == user_id)
        .order_by(APIUsage.created_at.desc())
    )
    
    result = (await session.execute(query)).all()
    

    def convert_to_usage_log(usage,name):
        return UsageHistoryItem.model_validate(
            {
                "id" : usage.id,
                "api_key_id" : usage.api_key_id,
                "key_name" : name,
                "endpoint" : usage.endpoint,
                "http_status" : usage.http_status,
                "response_time_ms" : usage.response_time_ms,
                "created_at" : usage.created_at
            }
        )
    
    
    log_history : list[UsageHistoryItem] = [
        convert_to_usage_log(usage,name)
        for usage,name in result
    ]
    
    response_obj = {
        "count" : len(log_history),
        "history" : [
            {idx : obj}
            for (idx,obj) in enumerate(log_history)
        ]
    }
    
    return UsageHistoryResponse.model_validate(response_obj)


async def get_all_users(session: AsyncSession) -> AdminUsersResponse:
    query = (
        select(
            Users.id,
            Users.email,
            Users.role,
            Users.created_at,
            func.count(APIKeys.id).label("total_keys"),
            func.count(APIKeys.id)
            .filter(APIKeys.status == "active")
            .label("active_keys"),
        )
        .outerjoin(APIKeys, Users.id == APIKeys.user_id)
        .group_by(Users.id)
        .order_by(Users.created_at.desc())
    )

    rows = (await session.execute(query)).all()

    users = [
        AdminUserItem(
            id=row.id,
            email=row.email,
            role=row.role,
            total_keys=row.total_keys,
            active_keys=row.active_keys,
            created_at=row.created_at,
        )
        for row in rows
    ]

    return AdminUsersResponse(
        total_users=len(users),
        users=[
            {idx : user
               for idx,user in enumerate(users) 
            }
            ],
    )
    
    
async def global_stats_for_admin(session : AsyncSession) -> AdminUsageResponse:
    
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    total_users = (
        await session.execute(select(func.count(Users.id)))
    ).scalar_one()

    keys_row = (
        await session.execute(
            select(
                func.count(APIKeys.id).label("total_keys"),
                func.count(APIKeys.id)
                .filter(APIKeys.status == "active")
                .label("active_keys"),
            )
        )
    ).one()

    usage_row = (
        await session.execute(
            select(
                func.count(APIUsage.id).label("total_requests_this_month"),
                func.count(APIUsage.id)
                .filter(APIUsage.http_status == 200)
                .label("successful_requests"),
                func.count(APIUsage.id)
                .filter(APIUsage.http_status != 200)
                .label("failed_requests"),
                func.avg(APIUsage.response_time_ms)
                .filter(APIUsage.http_status == 200)
                .label("avg_response_time_ms"),
            ).where(APIUsage.created_at >= month_start)
        )
    ).one()

    avg_ms = (
        round(float(usage_row.avg_response_time_ms), 2)
        if usage_row.avg_response_time_ms is not None
        else None
    )

    return AdminUsageResponse(
        total_users=total_users,
        total_keys=keys_row.total_keys,
        active_keys=keys_row.active_keys,
        total_requests_this_month=usage_row.total_requests_this_month,
        successful_requests=usage_row.successful_requests,
        failed_requests=usage_row.failed_requests,
        avg_response_time_ms=avg_ms,
    )