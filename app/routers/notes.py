from fastapi import APIRouter, status

from app.core.deps import CurrentUser
from app.database import SessionDep
from app.models import Note
from app.schemas import NoteCreate, NoteRead, NoteTrashRead, NoteUpdate, PurgeResult
from app.services import note_service

# BaseURL/notes
router = APIRouter(prefix="/notes", tags=["notes"])

# BaseURL/notes 
router =  APIRouter(prefix="/notes", tags=["notes"])

@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED) 
def create_note(payload: NoteCreate, db: SessionDep, user: CurrentUser) -> Note:     
    return note_service.create_note(db, user, payload)

@router.get("",response_model=list[NoteRead]) 
def list_notes(db: SessionDep, user: CurrentUser):   
    return note_service.list_notes(db, user)

# ---------------------------------------------------------------- trash
# These routes MUST be declared before the "/{note_id}" routes below. FastAPI matches
# routes in the order they are declared, so if GET "/{note_id}" came first, a request to
# GET /notes/trash would match it, try to parse "trash" as an int and fail with 422.

@router.get("/trash", response_model=list[NoteTrashRead])
def list_trash(db: SessionDep, user: CurrentUser) -> list[Note]:
    return note_service.list_trash(db, user)


@router.delete("/trash", status_code=status.HTTP_204_NO_CONTENT)
def empty_trash(db: SessionDep, user: CurrentUser) -> None:
    note_service.empty_trash(db, user)


@router.delete("/trash/expired", response_model=PurgeResult)
def purge_expired_trash(db: SessionDep, user: CurrentUser) -> PurgeResult:
    """Bonus: permanently delete this user's notes that were trashed more than 30 days ago."""
    purged = note_service.purge_expired_trash(db, user)
    return PurgeResult(purged=purged, older_than_days=note_service.TRASH_RETENTION_DAYS)


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: SessionDep, user: CurrentUser) -> Note:
    return note_service.get_owned_note(db, user, note_id)

@router.patch("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, payload: NoteUpdate, db: SessionDep, user: CurrentUser) -> Note:
    return note_service.update_note(db, user, note_id, payload)

@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: SessionDep, user: CurrentUser) -> None:
    """Soft delete: moves the note to the trash."""
    note_service.delete_note(db, user, note_id)

@router.post("/{note_id}/restore", response_model=NoteRead)
def restore_note(note_id: int, db: SessionDep, user: CurrentUser) -> Note:
    return note_service.restore_note(db, user, note_id)


@router.delete("/{note_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
def permanently_delete_note(note_id: int, db: SessionDep, user: CurrentUser) -> None:
    note_service.permanently_delete_note(db, user, note_id)