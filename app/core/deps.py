from typing import Annotated   
from fastapi import Depends, HTTPException, status 
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select   
from app.database import SessionDep 
from app.models import User   
from app.core.security import decode_access_token

oauth2_scheme =  OAuth2PasswordBearer(tokenUrl="auth/login")

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: SessionDep) -> User:     
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",         
        headers={"WWW-Authenticate": "Bearer"},     
        )
    user_id = decode_access_token(token)     
    if user_id is None:         
        raise credentials_error       
    user = db.get(User, user_id)     
    if user is None or not user.is_active:         
        raise credentials_error       
    return user
    
CurrentUser = Annotated[User, Depends(get_current_user)]