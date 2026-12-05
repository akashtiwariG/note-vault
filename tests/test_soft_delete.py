from datetime import timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import Note
from app.services.note_service import utcnow


# ---------------------------------------------------------------- helpers

def create_note(client: TestClient, user: dict[str, str], title: str = "My note") -> int:
    response = client.post("/notes", json={"title": title}, headers=user)
    return response.json()["id"]


def note_ids(client: TestClient, url: str, user: dict[str, str]) -> list[int]:
    """The ids of the notes returned by GET /notes or GET /notes/trash."""
    return [note["id"] for note in client.get(url, headers=user).json()]


def exists_in_db(note_id: int) -> bool:
    """Look in the database directly (a new session each time, so we always see fresh data)."""
    with SessionLocal() as db:
        return db.get(Note, note_id) is not None


def set_deleted_days_ago(note_id: int, days: int) -> None:
    """Pretend a note was deleted `days` days ago (we can't wait in a test)."""
    with SessionLocal() as db:
        db.get(Note, note_id).deleted_at = utcnow() - timedelta(days=days)
        db.commit()


# ---------------------------------------------------------------- soft delete

def test_delete_hides_note_from_list_and_get(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)

    assert client.delete(f"/notes/{note_id}", headers=alice).status_code == 204

    assert note_ids(client, "/notes", alice) == []
    assert client.get(f"/notes/{note_id}", headers=alice).status_code == 404
    assert exists_in_db(note_id)  # soft delete: the row is still there


def test_deleting_an_already_deleted_note_returns_404(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    assert client.delete(f"/notes/{note_id}", headers=alice).status_code == 404


def test_cannot_update_a_deleted_note(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    response = client.patch(f"/notes/{note_id}", json={"title": "new"}, headers=alice)
    assert response.status_code == 404


# ---------------------------------------------------------------- trash

def test_deleted_note_appears_in_trash(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    response = client.get("/notes/trash", headers=alice)

    assert response.status_code == 200
    assert response.json()[0]["id"] == note_id
    assert response.json()[0]["deleted_at"] is not None


def test_trash_shows_newest_deletion_first(client: TestClient, alice: dict[str, str]) -> None:
    old = create_note(client, alice, "old")
    new = create_note(client, alice, "new")
    client.delete(f"/notes/{old}", headers=alice)
    client.delete(f"/notes/{new}", headers=alice)
    set_deleted_days_ago(old, 2)

    assert note_ids(client, "/notes/trash", alice) == [new, old]


def test_empty_trash_keeps_active_notes(client: TestClient, alice: dict[str, str]) -> None:
    active = create_note(client, alice, "active")
    trashed = create_note(client, alice, "trashed")
    client.delete(f"/notes/{trashed}", headers=alice)

    assert client.delete("/notes/trash", headers=alice).status_code == 204

    assert note_ids(client, "/notes/trash", alice) == []
    assert note_ids(client, "/notes", alice) == [active]
    assert not exists_in_db(trashed)


# ---------------------------------------------------------------- restore

def test_restore_brings_note_back(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    response = client.post(f"/notes/{note_id}/restore", headers=alice)

    assert response.status_code == 200
    assert note_ids(client, "/notes", alice) == [note_id]
    assert note_ids(client, "/notes/trash", alice) == []


def test_restoring_an_active_note_returns_409(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)

    assert client.post(f"/notes/{note_id}/restore", headers=alice).status_code == 409


# ---------------------------------------------------------------- permanent delete

def test_permanently_deleting_an_active_note_returns_409(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)

    assert client.delete(f"/notes/{note_id}/permanent", headers=alice).status_code == 409
    assert exists_in_db(note_id)


def test_permanently_deleting_a_trashed_note_removes_it(client: TestClient, alice: dict[str, str]) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    assert client.delete(f"/notes/{note_id}/permanent", headers=alice).status_code == 204

    assert note_ids(client, "/notes/trash", alice) == []
    assert not exists_in_db(note_id)


# ---------------------------------------------------------------- ownership

def test_other_user_cannot_see_restore_or_delete_my_trashed_note(
    client: TestClient, alice: dict[str, str], bob: dict[str, str]
) -> None:
    note_id = create_note(client, alice)
    client.delete(f"/notes/{note_id}", headers=alice)

    assert note_ids(client, "/notes/trash", bob) == []
    assert client.post(f"/notes/{note_id}/restore", headers=bob).status_code == 404
    assert client.delete(f"/notes/{note_id}/permanent", headers=bob).status_code == 404

    # Alice's note is untouched and still in her trash.
    assert note_ids(client, "/notes/trash", alice) == [note_id]


# ---------------------------------------------------------------- bonus: purge after 30 days

def test_purge_removes_only_notes_deleted_over_30_days_ago(client: TestClient, alice: dict[str, str]) -> None:
    expired = create_note(client, alice, "expired")
    recent = create_note(client, alice, "recent")
    client.delete(f"/notes/{expired}", headers=alice)
    client.delete(f"/notes/{recent}", headers=alice)
    set_deleted_days_ago(expired, 31)
    set_deleted_days_ago(recent, 29)

    response = client.delete("/notes/trash/expired", headers=alice)

    assert response.json()["purged"] == 1
    assert not exists_in_db(expired)
    assert note_ids(client, "/notes/trash", alice) == [recent]