
from fastapi import APIRouter , Depends
from fastapi.responses import JSONResponse

from app.Auth.api_key_auth import check_authority
from app.database import get_db
from app.models.APIUsage import count_logs_of_current_month
from app.models.APIKeys import APIKeys
from app.Schemas.user import UserPublic
from sqlalchemy.ext.asyncio import AsyncSession



router = APIRouter(prefix = "/v1",
                   tags = ["Protected Routes"]
                   )

@router.get("/demo",
            summary = "Example Protected Route"
            )
async def get_remaining_quota(
    user : APIKeys = Depends(check_authority),
    session : AsyncSession = Depends(get_db)
):
    
    successfull_requests = await count_logs_of_current_month(session,user.id,200)
    
    quota_remaining = user.monthly_limit - successfull_requests
    
    return JSONResponse(
        status_code = 200,
        content = {
            "Total Limit" : user.monthly_limit,
            "Used Limit" : successfull_requests,
            "Remaining Limit" : quota_remaining
        }
    )


@router.get("/demo2",
            summary = "Example Protected Route 2",
            response_model = UserPublic
            )
async def get_remaining_quota(
    user : APIKeys = Depends(check_authority),
    session : AsyncSession = Depends(get_db)
):
   
   return user.user 