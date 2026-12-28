from fastapi import Depends , HTTPException

from sqlalchemy import Enum as SAEnum , DateTime , select 
from sqlalchemy.orm import Mapped , mapped_column , relationship
from sqlalchemy.ext.asyncio import AsyncSession

from uuid import UUID
import uuid
import enum
from datetime import datetime,timezone

from app.database import Base , get_db
from app.Schemas.user import User
# from app.Schemas.user import UserPublic
from app.models.APIKeys import APIKeys


class UserRole(str , enum.Enum):
    USER = "user"
    ADMIN = "admin"
    
class Users(Base):
    __tablename__ = "users"
    
    id : Mapped[UUID] = mapped_column(primary_key = True , default = uuid.uuid4)
    email : Mapped[str] = mapped_column(nullable = False , unique = True , index = True)
    password : Mapped[str] = mapped_column(nullable = False)
    role : Mapped[UserRole] = mapped_column(
        SAEnum(UserRole , name = "user_role"),
        default = UserRole.USER,
        server_default = "user",
        nullable = False
    )
    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc)
    )
    
    
    api_keys : Mapped[list["APIKeys"]] = relationship(
        back_populates = "user",
        cascade = "all, delete-orphan",
        passive_deletes = True
    )
    

async def create_user(session : AsyncSession,
                      user : dict) -> UUID:
    new_user = Users(
        email = user["email"],
        password = user["password"],
        role = user["role"]
    )
    
    session.add(new_user)
    await session.flush()
    
    return new_user.id

async def get_user_by_email(session : AsyncSession,
                            email : str) -> Users | None:
    
    query = select(Users).where(Users.email == email)
    
    result = await session.execute(query)
    
    return result.scalar_one_or_none()


async def verify_user_not_exist(user : User,
                                session : AsyncSession = Depends(get_db)) -> AsyncSession:
    
    existing_user = await get_user_by_email(session,user.email)
    
    if (existing_user is not None):
        raise HTTPException(status_code = 409,
                            detail = "Invalid Credentials")
    return session

async def verify_user_exist(user : User,
                            session : AsyncSession = Depends(get_db)) -> AsyncSession:
    
    existing_user = await get_user_by_email(session,user.email)
    
    if (existing_user is None):
        raise HTTPException(status_code = 401,
                            detail = "Invalid Credentials")
    return session



async def get_userid_by_email(session : AsyncSession,
                            email : str) -> UUID | None:
    
    query = select(Users).where(Users.email == email)
    
    result = await session.execute(query)
    
    id = result.scalar_one_or_none()
    
    return (id.id if id is not None else id)


    
    