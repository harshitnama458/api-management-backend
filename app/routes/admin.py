from fastapi import APIRouter , Depends , HTTPException , status

from app.Auth.authentication import get_current_user
from app.Schemas.analytics_schemas import AdminUsersResponse , AdminUsageResponse
from app.database import get_db
from app.models.analytics_functions import get_all_users as all_users , global_stats_for_admin

from sqlalchemy.ext.asyncio import AsyncSession

def admin_role_required(user : dict = Depends(get_current_user)) -> dict :
    
    if user.get("role") != "admin" :
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail = "Unauthorized Access!"
        )
    return user


router = APIRouter(
    prefix = "/admin",
    tags = ["Admin"]
    )


@router.get("/users",
            summary = "List registered users",
            response_model = AdminUsersResponse
            )
async def get_all_users(user : dict = Depends(admin_role_required),
                        session : AsyncSession = Depends(get_db)
                        ):
    
    list_of_users : AdminUsersResponse = await all_users(session)
    
    return list_of_users 


@router.get("/usage",
            summary = "Global usage stats",
            response_model = AdminUsageResponse
            )
async def get_global_stats(user : dict = Depends(admin_role_required),
                           session : AsyncSession = Depends(get_db)
                           ):
    
    stats : AdminUsageResponse = await global_stats_for_admin(session)
    
    return stats