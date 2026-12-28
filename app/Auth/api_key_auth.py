import time
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.database import get_db
from app.models.APIKeys import APIKeys
from app.models.APIUsage import APIUsage  
from app.routes.api_key import hash_api_key

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def _log_usage(
    session: AsyncSession,
    api_key_id,
    endpoint: str,
    http_status: int,
    start_time: float,
) -> None:
    
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    log_entry = APIUsage(
        api_key_id=api_key_id,
        endpoint=endpoint,
        http_status=http_status,
        response_time_ms=round(elapsed_ms, 2),
    )
    session.add(log_entry)
    await session.commit()


async def check_authority(
    request: Request,
    raw_key: str | None = Security(api_key_header),
    session: AsyncSession = Depends(get_db),
) -> APIKeys:
    start_time = time.perf_counter()
    endpoint = request.url.path

    # 1. Missing header (no api_key_id to log)
    if not raw_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header.",
        )

    # 2. Hash & lookup key
    key_hash = hash_api_key(raw_key)
    result = await session.execute(select(APIKeys).options(joinedload(APIKeys.user)).where(APIKeys.key_hash == key_hash))
    api_key = result.scalar_one_or_none()

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )

    # 3. Check revoked or expired
    now = datetime.now(timezone.utc)
    if api_key.status != "active" or (api_key.expires_at and api_key.expires_at < now):
        await _log_usage(session, api_key.id, endpoint, status.HTTP_403_FORBIDDEN, start_time)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key is revoked or expired.",
        )

    # 4. Monthly quota check (PostgreSQL)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    count_result = await session.execute(
        select(func.count(APIUsage.id)).where(
            APIUsage.api_key_id == api_key.id,
            APIUsage.created_at >= month_start,
            APIUsage.http_status == 200,
        )
    )
    used_this_month = count_result.scalar_one()

    if used_this_month >= api_key.monthly_limit:
        await _log_usage(
            session, api_key.id, endpoint, status.HTTP_429_TOO_MANY_REQUESTS, start_time
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Monthly API quota exceeded.",
        )

    # 5. Valid request — log and return the key object
    await _log_usage(session, api_key.id, endpoint, status.HTTP_200_OK, start_time)
    return api_key