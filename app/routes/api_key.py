import hashlib
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.Auth.authentication import get_current_user
from app.database import get_db
from app.models.APIKeys import APIKeys , store_api_key , get_user_api_keys , get_key_by_keyid , revoke_apikey , update_monthly_limit
from app.models.Users import get_user_by_email
from app.Schemas.apikey import APIKey,APIKeyResponse

router = APIRouter(prefix="/api-keys")


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


@router.post(
    "/",
    tags=["API Keys"],
    summary="Generates API Key",
)
async def gen_api_key(
    key_name: str,
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    api_prefix = "dk_live_"
    api_key = api_prefix + secrets.token_urlsafe(32)

    current_user = await get_user_by_email(session, user.get("email"))
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    api_metadata = APIKey(
        user_id=current_user.id,
        key_hash=hash_api_key(api_key),
        key_prefix=api_key[:16],
        name=key_name,
        status="active",
    )

    try:
        await store_api_key(session, api_metadata)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An API key with this name already exists.",
        )
    except Exception:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate API key.",
        )

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "API-Key": api_key,
            "message": "This is the last time the key is shown to you so save it and don't share it!",
        },
    )
    
    
@router.get("/",
            tags = ["API Keys"],
            summary = "List users all API-Keys metadata",
            response_model = list[APIKeyResponse]
            )
async def get_all_keys(
    user : dict = Depends(get_current_user),
    session : AsyncSession = Depends(get_db)
    ):
    
    current_user = await get_user_by_email(session,user.get("email"))
    
    keys_orm : list[APIKeys] = await get_user_api_keys(session,current_user.id)
    
    # api_keys = [
    #     APIKeyResponse.model_validate(k) for k in keys_orm
    # ]
    
    return keys_orm


@router.get("/{key_id}",
            tags = ["API Keys"],
            summary = "Get Api-Key's meta data",
            response_model = APIKeyResponse
            )
async def get_key(key_id : UUID,
                  user : dict = Depends(get_current_user),
                  session : AsyncSession = Depends(get_db)
                  ):
    
    key_metadata : APIKeys = await get_key_by_keyid(session,key_id,user.get("email"))
    
    if key_metadata is None:
        raise HTTPException(
            status_code = 404,
            detail = f"API-Key with key_id {key_id} not found!"
        )
        
    return key_metadata


@router.delete("/{key_id}",
               tags = ["API Keys"],
               summary = "Revoke the API-Key",
               response_model = APIKeyResponse
               )
async def revoke(
    key_id : UUID,
    user : dict = Depends(get_current_user),
    session : AsyncSession = Depends(get_db)
):
    
    key_metadata = APIKeys = await get_key_by_keyid(session,key_id,user.get("email"))
    
    if key_metadata is None:
            raise HTTPException(
                status_code = 404,
                detail = f"API-Key with key_id {key_id} not found!"
            )
            
    if key_metadata.status == "revoked":
        return key_metadata
    
    updated_key : APIKeys = await revoke_apikey(session,key_id)
    
    await session.commit()
    
    return updated_key


@router.patch("/{key_id}/limit",
              tags = ["API Keys"],
              summary = "update usage limit",
              response_model = APIKeyResponse
              )
async def update_limit(
    key_id : UUID,
    limit : int,
    user : dict = Depends(get_current_user),
    session : AsyncSession = Depends(get_db)
):
    
    key_metadata : APIKeys = await get_key_by_keyid(session,key_id,user.get("email"))
        
    if (key_metadata is None) or (key_metadata.status == "revoked"):
            raise HTTPException(
                status_code = 404,
                detail = f"API-Key with key_id {key_id} not found!"
            )
            
    if key_metadata.monthly_limit == limit:
            return key_metadata
        
    updated_key : APIKeys = await update_monthly_limit(session,key_id,limit)
    
    await session.commit()
    
    return updated_key