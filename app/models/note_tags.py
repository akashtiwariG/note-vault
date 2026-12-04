  
from sqlalchemy import Table, Column, ForeignKey 
from app.database import Base 
note_tags=Table( 
    "note_tags", 
    Base.metadata,
    Column("note_id", ForeignKey("notes.id", ondelete="CASCADE"), primary_key=True), 
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True), )