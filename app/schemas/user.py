from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr , Field

class UserCreate(BaseModel):
    email:EmailStr
    name:str = Field(min_length=1,max_length=100)
    password:str = Field(min_length=8,max_length=128)

class UserRead(BaseModel):
         model_config = ConfigDict(from_attributes=True)
         id: int     
         email: EmailStr     
         name: str     
         is_active: bool     
         created_at: datetime  

class Token(BaseModel):
         access_token: str     
         token_type: str = "bearer"