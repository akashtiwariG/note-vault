from datetime import datetime
from sqlalchemy import ( String, Text, ForeignKey, func, ) 
from sqlalchemy.orm import ( Mapped, mapped_column, relationship, ) 
from app.database import Base 
from app.models.note_tags import note_tags 

class Note(Base):
    __tablename__ = "notes" 
    id: Mapped[int] = mapped_column( primary_key=True ) 
    title: Mapped[str] = mapped_column( String(200) ) 
    content: Mapped[str] = mapped_column( Text, default="" ) 
    is_pinned: Mapped[bool] = mapped_column( default=False ) 
    user_id: Mapped[int] = mapped_column( 
        ForeignKey("users.id", ondelete="CASCADE"),index=True) 
    created_at: Mapped[datetime] = mapped_column( server_default=func.now() ) 
    updated_at: Mapped[datetime] = mapped_column( server_default=func.now(), onupdate=func.now() ) 
    user: Mapped["User"] = relationship( back_populates="notes" ) 
    tags: Mapped[list["Tag"]] = relationship( secondary=note_tags, back_populates="notes" ) 
    deleted_at: Mapped[datetime|None] = mapped_column(index=True)

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def __repr__(self) -> str: 
        return f"<Note id={self.id} title={self.title}>"