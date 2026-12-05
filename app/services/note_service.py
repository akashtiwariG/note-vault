from fastapi import HTTPException , status
from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session
from datetime import datetime,timedelta,timezone
from app.models import Note,User
from app.schemas import NoteCreate,NoteUpdate
from sqlalchemy.orm.attributes import flag_modified


TRASH_RETENTION_DAYS=30

IS_ACTIVE = Note.deleted_at.is_(None)
IS_TRASHED = Note.deleted_at.is_not(None)

# ---helpers---------
def utcnow() -> datetime:
     return datetime.now(timezone.utc).replace(tzinfo=None)

def _owned_notes(user: User) -> Select[tuple[Note]]:
    """Base query: every note of this user, active or trashed."""
    return select(Note).where(Note.user_id == user.id)

def _active_notes(user: User) -> Select[tuple[Note]]:
    """Base query for everything a user normally sees: their notes that are not in the trash."""
    return _owned_notes(user).where(IS_ACTIVE)


def _trashed_notes(user: User) -> Select[tuple[Note]]:
    """Base query for the user's trash."""
    return _owned_notes(user).where(IS_TRASHED)


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")


def _set_deleted_at(note: Note, value: datetime | None) -> None:
    """Move a note into or out of the trash without bumping updated_at.

    Note.updated_at has onupdate=func.now(), so any UPDATE would normally reset it.
    Marking updated_at as modified makes SQLAlchemy write back its current value instead,
    so trashing and restoring keep the note's original position in GET /notes.
    """
    note.deleted_at = value
    flag_modified(note, "updated_at")


# the previous get_owned_note function modified to escape the trap 4
def get_owned_note(db:Session,user:User,note_id:int) -> Note:
    #note=db.get(Note,note_id)
    """An ACTIVE note owned by the user. Trashed, missing or foreign notes give 404.

    Used by GET, PATCH and soft DELETE of /notes/{id}.
    """
    note = db.scalar(_active_notes(user).where(Note.id == note_id))
    if note is None:
        raise _not_found()
    return note

    # if note is None or note.user_id != user.id:
    #     raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Note not found")
    # return note

def get_owned_note_any_state(db: Session, user: User, note_id: int) -> Note:
    """A note owned by the user, active OR trashed. Missing or foreign notes give 404.

    Only restore and permanent delete use this, because they must be able to find trashed notes.
    """
    note = db.scalar(_owned_notes(user).where(Note.id == note_id))
    if note is None:
        raise _not_found()
    return note


def list_notes(db: Session, user: User) -> list[Note]:
        stmt = _active_notes(user).order_by(Note.is_pinned.desc(), Note.updated_at.desc()) 
        return list[Note](db.scalars(stmt))

def create_note(db: Session, user: User, payload: NoteCreate) -> Note:
        note = Note(**payload.model_dump(), user_id= user.id)     
        db.add(note)     
        db.commit()    
        db.refresh(note)     
        return note

def update_note(db: Session, user: User, note_id: int, payload: NoteUpdate) -> Note:
    note = get_owned_note(db, user, note_id)     
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():    
        setattr(note, field, value)
    db.commit()
    db.refresh(note)
    return note

def delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned_note(db, user, note_id)
    #db.delete(note)    
    _set_deleted_at(note, utcnow()) 
    db.commit()


# ---------------------------------------------------------------- trash

def list_trash(db: Session, user: User) -> list[Note]:
    """The user's trashed notes, most recently deleted first."""
    stmt = _trashed_notes(user).order_by(Note.deleted_at.desc(), Note.id.desc())
    return list(db.scalars(stmt))


def restore_note(db: Session, user: User, note_id: int) -> Note:
    note = get_owned_note_any_state(db, user, note_id)
    if note.deleted_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Note is not in the trash")
    _set_deleted_at(note, None)
    db.commit()
    db.refresh(note)
    return note


def permanently_delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned_note_any_state(db, user, note_id)
    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Note is still active; move it to the trash first",
        )
    db.delete(note)
    db.commit()


def empty_trash(db: Session, user: User) -> int:
    """Permanently delete every trashed note of this user. Returns how many were removed."""
    stmt = delete(Note).where(Note.user_id == user.id, IS_TRASHED)
    #result = db.execute(stmt, execution_options={"synchronize_session": False})
    result = db.execute(stmt)
    db.commit()
    return result.rowcount


def purge_expired_trash(
    db: Session,
    user: User | None = None,
    older_than_days: int = TRASH_RETENTION_DAYS,
) -> int:
    """Permanently delete notes that have been in the trash longer than `older_than_days`.

    With a user: only that user's notes (used by the API). Without: every user (used by the
    scripts/purge_trash.py job). Returns how many notes were removed.
    """
    cutoff = utcnow() - timedelta(days=older_than_days)
    stmt = delete(Note).where(IS_TRASHED, Note.deleted_at < cutoff)
    if user is not None:
        stmt = stmt.where(Note.user_id == user.id)
    #result = db.execute(stmt, execution_options={"synchronize_session": False})
    result = db.execute(stmt)
    db.commit()
    return result.rowcount