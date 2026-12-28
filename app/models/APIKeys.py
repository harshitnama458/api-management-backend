from app.database import Base 
from app.Schemas.apikey import APIKey
# from app.models.Users import Users

from sqlalchemy.orm import Mapped,mapped_column, relationship
from sqlalchemy import select , update , DateTime , String , ForeignKey , UniqueConstraint , CheckConstraint  , func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
import uuid
from datetime import datetime , timezone

class APIKeys(Base):
    __tablename__ = "api_keys"
    
    id : Mapped[UUID] = mapped_column(primary_key = True , default = uuid.uuid4)
    user_id : Mapped[UUID] = mapped_column(ForeignKey("users.id" , ondelete = "CASCADE"),nullable = False,index = True)
    key_hash : Mapped[str] = mapped_column(nullable = False , unique = True )
    key_prefix : Mapped[str] = mapped_column(String(20),nullable = False)
    name : Mapped[str] = mapped_column(String(25),nullable = False)
    status : Mapped[str] = mapped_column(String(12),nullable = False,default = "active")
    monthly_limit : Mapped[int] = mapped_column(nullable = False , default = 1000)
    expires_at : Mapped[datetime | None] = mapped_column(DateTime(timezone = True),nullable = True )
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone = True),nullable = False , default = lambda: datetime.now(timezone.utc))
    
    api_logs : Mapped[list["APIUsage"]] = relationship(
        back_populates = "api_key",
        cascade = "all, delete-orphan",
        passive_deletes = True
    )
    
    user: Mapped["Users"] = relationship(back_populates="api_keys")
    
    
    __table_args__ = (
        UniqueConstraint("user_id","name",name = "uq_api_keys_user_name"),
        CheckConstraint(
            "status IN ('active','revoked')",
            name = "ck_api_keys_status"
        ),
        CheckConstraint("monthly_limit >= 0", name="ck_api_keys_monthly_limit")
    )
    
async def store_api_key(session : AsyncSession,
                        api_metadata : APIKey
                        ) -> APIKeys:
    
    new_key = APIKeys(**api_metadata.model_dump())
    
    session.add(new_key)
    await session.flush()
    return new_key
    
async def get_user_api_keys(session,
                            user_id : UUID
                            ) -> list[APIKeys]:
    
    query = select(APIKeys).where(APIKeys.user_id == user_id)
    
    result = await session.execute(query)
    
    return result.scalars().all()

async def get_key_by_keyid(session : AsyncSession,
                           key_id : UUID,
                           expected_user_email : str
                           ) -> APIKeys | None :
    
    query = select(APIKeys).join(APIKeys.user).where(APIKeys.id == key_id , Users.email == expected_user_email)
    
    result = await session.execute(query)
    
    return result.scalar_one_or_none()


async def revoke_apikey(
    session : AsyncSession ,
    key_id : UUID
) -> APIKeys | None :
    
    query = (
        update(APIKeys)
        .where(APIKeys.id == key_id )
        .values(status = "revoked")
        .returning(APIKeys)
    )
    
    result = await session.execute(query)
    
    await session.flush()
    
    return result.scalar_one_or_none()

async def update_monthly_limit(
    session : AsyncSession,
    key_id : UUID,
    new_limit : int
) -> APIKeys | None:
    
    query = (
        update(APIKeys)
        .where(APIKeys.id == key_id)
        .values(monthly_limit = new_limit)
        .returning(APIKeys)
    )
    
    result = await session.execute(query)
    
    await session.flush()
    
    return result.scalar_one_or_none()

async def _does_hashed_key_exist(session : AsyncSession,
                               hashed_key : str) -> APIKeys | None:
    
    query = select(APIKeys).where(hashed_key == APIKeys.key_hash)
    result = await session.execute(query)
    return result.scalar_one_or_none()

async def count_total_keys(session : AsyncSession,user_id : UUID) -> int:
    
    query = select(func.count(APIKeys.id)).join(Users).where(Users.id == APIKeys.user_id)
    total_keys = await session.execute(query)
    
    return total_keys

async def count_active_keys(session : AsyncSession , user_id : UUID) -> int:
    
    query = select(func.count(APIKeys.id)).join(Users).where(Users.id == APIKeys.user_id,APIKeys.status == "active")
    active_keys = await session.execute(query)
    
    return active_keys