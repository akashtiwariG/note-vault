from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.security import create_access_token 
from app.database import SessionDep 
from app.schemas import Token, UserCreate, UserRead 
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])  

@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED) 
def register(payload: UserCreate, db: SessionDep):     
    return user_service.register(db, payload) 

@router.post("/login", response_model=Token) 
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: SessionDep ):     
    user = user_service.authenticate(db, form.username, form.password)       
    if user is None:         
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,           
                            detail="Incorrect Email or Password",             
                            headers={"WWW-Authenticate":"Bearer"},)       
    if not user.is_active:         
        raise HTTPException(status_code=status.HTTP_403_FORBIDDENm, detail="Inactive User")       
    return Token(access_token=create_access_token(user.id))

@router.post("/test") 
def test(     form: Annotated[OAuth2PasswordRequestForm, Depends()] ):     
    return {         "username": form.username,         "password": form.password     }