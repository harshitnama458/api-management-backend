import jwt
from datetime import datetime,timedelta,timezone

from fastapi import HTTPException , status , Depends
from fastapi.security import HTTPBearer , HTTPAuthorizationCredentials
from app.config import settings


def create_access_token(email : str , role : str) -> str:
    
    payload = {"email" : email,
               "role" : role ,
               "type" : "access",
               "exp" : datetime.now(timezone.utc) + timedelta(minutes = 10)
               }
    
    token = jwt.encode(payload,
                       settings.SECRET_KEY,
                       algorithm = settings.ALGORITHM
                       )
    
    return token


def verify_access_token(token : str) -> dict:
    try:
        payload = jwt.decode(token,
                            settings.SECRET_KEY,
                            algorithms = [settings.ALGORITHM])
    
        return payload
    
    except jwt.ExpiredSignatureError : 
        raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,
                            detail = "Invalid Token")
    except jwt.InvalidTokenError :
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid Token"
        )
        
security = HTTPBearer()

def get_current_user(
    credentials : HTTPAuthorizationCredentials = Depends(security)
) -> dict :
    
    token = credentials.credentials
    payload = verify_access_token(token)
    
    user_email = payload.get("email")
    role = payload.get("role")
    
    if user_email is None:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid token payload"
        )
        
    return {"email" : user_email , "role" : role}




# def verify_refresh_token(token : str) -> dict:
#     try:
#         payload = jwt.decode(token,
#                              settings.SECRET_KEY,
#                              algorithms = [settings.ALGORITHM])
#     except jwt.ExpiredSignatureError:
#         raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,
#                             detail = "Invalid Token")
#     except jwt.InvalidTokenError :
#         raise HTTPException(
#             status_code = status.HTTP_401_UNAUTHORIZED,
#             detail = "Invalid Token"
#         )
        
#     if payload.get("type") != "refresh" :
#         raise HTTPException(
#             status_code = status.HTTP_401_UNAUTHORIZED,
#             detail = "Invalid Token"
#         )
        
#     return payload


# def create_refresh_token(email : str , role : str) -> str:
    
#     payload = {"email" : email,
#                "role" : role ,
#                "type" : "refresh",
#                "exp" : datetime.now(timezone.utc) + timedelta(minutes = 10)
#                }
    
#     token = jwt.encode(payload,
#                        settings.SECRET_KEY,
#                        algorithm = settings.ALGORITHM
#                        )
    
#     return token