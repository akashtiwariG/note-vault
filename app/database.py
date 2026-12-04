from typing import Annotated

from fastapi import Depends

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine=create_engine(settings.database_url,echo=settings.debug,pool_pre_ping=True)

SessionLocal=sessionmaker(bind=engine,autoflush=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db=SessionLocal() 
    try:
        yield db
    finally:
        db.close()

SessionDep=Annotated[Session,Depends(get_db)]
