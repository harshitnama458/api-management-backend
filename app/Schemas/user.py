from pydantic import BaseModel , EmailStr , Field , ConfigDict
from typing import Annotated
from datetime import datetime
from uuid import UUID


class User(BaseModel):
    email : Annotated[EmailStr,Field(...,description = "User Email Address" , example = "johndoe@gmail.com")]
    password : Annotated[str,Field(...,description = "Password of the User" , example = "password")]
    # role : Annotated[str,Field(description = "role of the user created",example = "user")]
   
    
class UserPublic(BaseModel):
    model_config = ConfigDict(extra = "ignore" , from_attributes = True)
    
    id : Annotated[ UUID , Field(...,description = "Id of the User")]
    email : Annotated[ str , Field(...,description = "User Email Address" , example = "johndoe@gmail.com")]
    role : Annotated[ str , Field(...,description = "role of the user",example = "admin")]
    created_at : Annotated[ datetime , Field(...,description = "date at which user created")]