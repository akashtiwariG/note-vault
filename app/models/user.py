from datetime import datetime
from sqlalchemy import String, func 
from sqlalchemy.orm import Mapped, mapped_column, relationship 
from app.database import Base 

class User(Base): 

    __tablename__ = "users" 
    
    id: Mapped[int] = mapped_column(primary_key=True) 
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True) 
    name: Mapped[str] = mapped_column(String(100)) 
    hashed_password: Mapped[str] = mapped_column(String(255)) 
    is_active: Mapped[bool] = mapped_column(default=True) 
    created_at: Mapped[datetime] = mapped_column(server_default=func.now()) 
    notes: Mapped[list["Note"]] = relationship( back_populates="user", cascade="all, delete-orphan" ) 
    tags: Mapped[list["Tag"]] = relationship( back_populates="user", cascade="all, delete-orphan" ) 
    bio: Mapped[str|None] = mapped_column(String(255))

    # `notes` above loads EVERY note, trashed ones included (it is kept for the
    # delete-orphan cascade). Use `active_notes` whenever notes are read for display.
    active_notes: Mapped[list["Note"]] = relationship(
        primaryjoin="and_(User.id == Note.user_id, Note.deleted_at.is_(None))",
        order_by="(Note.is_pinned.desc(), Note.updated_at.desc())",
        viewonly=True,
    )
    def __repr__(self) -> str: 
        return f"<User id={self.id} email={self.email}>"