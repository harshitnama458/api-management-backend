from fastapi import APIRouter , Depends , HTTPException
from fastapi.responses import JSONResponse

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.Schemas.user import User , UserPublic
from app.models.Users import verify_user_not_exist ,verify_user_exist, create_user , get_user_by_email
from app.Auth.encryption import encrypt_password , verify_password
from app.Auth.authentication import create_access_token , get_current_user
from app.database import get_db

import asyncio


router = APIRouter(prefix = "/auth")

@router.post("/register",
             tags = ["Authentication"],
             summary = "Creates a developer account"
             )
async def create_account(user : User,
                   session : AsyncSession = Depends(verify_user_not_exist)
                   ):
    user_dict = user.model_dump()
    
    user_dict["password"] = encrypt_password(user_dict.get("password"))
    user_dict["role"] = "user"
    
    try:
        new_user_id = await create_user(session,user_dict)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code = 409,
                            detail = "Invalid Credential")
    
    return JSONResponse(status_code = 201,
                        content = {"Status" : "User Created"}
                        )
    
    
@router.post("/login",
             tags = ["Authentication"],
             summary = "login route"
             )
async def login(user : User,
                session : AsyncSession = Depends(verify_user_exist)):
    
    user_details = await get_user_by_email(session,user.email)
    
    password_ok = asyncio.to_thread(verify_password , user_details.password , user.password)
    
    if not(password_ok):
        raise HTTPException(
            status_code = 409,
            detail = "Invalid Credentials"
            )
        
    access_token = create_access_token(user.email , user_details.role)
    # refresh_token = create_refresh_token(user.email , user_details.role)
    
    return JSONResponse(status_code = 200,
                        content = {"access_token" : access_token})
    
    
@router.get("/me",
            tags = ["Authentication"],
            summary = "return the current users details",
            response_model = UserPublic )
async def logged_in_user(user : dict = Depends(get_current_user),
                         session : AsyncSession = Depends(get_db)):
    current_user = await get_user_by_email(session,user.get("email"))
    
    return UserPublic.model_validate(current_user)