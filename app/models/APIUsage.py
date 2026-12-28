from app.database import Base
from app.Schemas.apiusage import APIUsageRequest
# from app.Schemas.analytics_schemas import AnalyticsSummary

from sqlalchemy.orm import Mapped , mapped_column , relationship
from sqlalchemy import DateTime , ForeignKey , select , func
from sqlalchemy.ext.asyncio import AsyncSession

import uuid
from datetime import datetime , timezone


class APIUsage(Base):
    __tablename__ = "api_usage"
    
    id : Mapped[uuid.UUID] = mapped_column(primary_key = True , default = uuid.uuid4)
    api_key_id : Mapped[uuid.UUID] = mapped_column(ForeignKey("api_keys.id",ondelete = "CASCADE") , index = True , nullable = False)
    endpoint : Mapped[str] = mapped_column(nullable = False)
    http_status : Mapped[int] = mapped_column(nullable = False)
    response_time_ms : Mapped[float] = mapped_column(nullable = False)
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone = True),nullable = False , default = lambda: datetime.now(timezone.utc))
    
    api_key: Mapped["APIKeys"] = relationship(back_populates="api_logs")
    
async def create_api_log(
    session : AsyncSession,
    log_entry : APIUsageRequest
) -> APIUsage:
    
    new_log = APIUsage(**log_entry.model_dump())
    
    session.add(new_log)
    await session.flush()
    return new_log

async def count_logs(session,api_key,month_start,http_status):
    
    query = select(func.count(APIUsage.id)).where(
                    APIUsage.api_key_id == api_key,
                    APIUsage.created_at >= month_start,
                    APIUsage.http_status == http_status,
                )
    
    count_result = await session.execute(query)
    used_this_month = count_result.scalar_one()
    
    return used_this_month

async def count_logs_of_current_month(session,api_key,http_status):
    
    month_start = datetime.now(timezone.utc).replace(day = 1 , hour = 0 , minute = 0 ,second = 0 , microsecond = 0)
    
    return await count_logs(session,api_key,month_start,http_status)

