from fastapi import HTTPException,status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password,verify_password
from app.models import User
from app.schemas import UserCreate

def get_by_email(db:Session,email:str) -> User|None:
    return db.scalar(select(User).where(User.email == email.lower()))

def register(db: Session, payload: UserCreate) ->User:     
    if get_by_email(db, payload.email) is not None:         
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email already exists")       
    user = User(email=payload.email.lower(), name=payload.name,hashed_password=hash_password(payload.password))       
    db.add(user)     
    db.commit()    
    db.refresh(user)     
    return user

def authenticate(db: Session, email: str, password: str) -> User | None:
     user = get_by_email(db, email)     
     if user is None or not verify_password(password, user.hashed_password):
                 return None     
     return user
