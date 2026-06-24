"""
Announcement endpoints for the High School Management System API
"""

from datetime import date
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


def _parse_date(value: Optional[str], field_name: str) -> Optional[date]:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{field_name} must use YYYY-MM-DD format") from exc


def _to_api_shape(document: Dict[str, Any]) -> Dict[str, Any]:
    today = date.today().isoformat()
    starts_at = document.get("starts_at")
    expires_at = document["expires_at"]
    is_active = (starts_at is None or starts_at <= today) and expires_at >= today

    return {
        "id": str(document["_id"]),
        "title": document["title"],
        "message": document["message"],
        "starts_at": starts_at,
        "expires_at": expires_at,
        "is_active": is_active
    }


def _ensure_authenticated_teacher(teacher_username: Optional[str]) -> Dict[str, Any]:
    if not teacher_username:
        raise HTTPException(status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    return teacher


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_announcements(
    include_inactive: bool = False,
    teacher_username: Optional[str] = Query(None)
) -> List[Dict[str, Any]]:
    """
    Get announcements.

    - Returns active announcements by default.
    - Set include_inactive=true to fetch all announcements (requires teacher auth).
    """
    today = date.today().isoformat()

    if include_inactive:
        _ensure_authenticated_teacher(teacher_username)
        query: Dict[str, Any] = {}
    else:
        query = {
            "$and": [
                {"expires_at": {"$gte": today}},
                {
                    "$or": [
                        {"starts_at": None},
                        {"starts_at": {"$lte": today}}
                    ]
                }
            ]
        }

    announcements = announcements_collection.find(query).sort([
        ("expires_at", 1),
        ("_id", -1)
    ])
    return [_to_api_shape(announcement) for announcement in announcements]


@router.post("", response_model=Dict[str, Any])
@router.post("/", response_model=Dict[str, Any])
def create_announcement(
    title: str,
    message: str,
    expires_at: str,
    starts_at: Optional[str] = Query(None),
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Create a new announcement. Expires_at is required; starts_at is optional."""
    _ensure_authenticated_teacher(teacher_username)

    title = title.strip()
    message = message.strip()
    if not title or not message:
        raise HTTPException(status_code=400, detail="title and message are required")

    parsed_start = _parse_date(starts_at, "starts_at")
    parsed_expires = _parse_date(expires_at, "expires_at")
    if parsed_expires is None:
        raise HTTPException(status_code=400, detail="expires_at is required")

    if parsed_start and parsed_expires < parsed_start:
        raise HTTPException(status_code=400, detail="expires_at cannot be earlier than starts_at")

    new_doc = {
        "title": title,
        "message": message,
        "starts_at": parsed_start.isoformat() if parsed_start else None,
        "expires_at": parsed_expires.isoformat()
    }

    result = announcements_collection.insert_one(new_doc)
    created = announcements_collection.find_one({"_id": result.inserted_id})
    if not created:
        raise HTTPException(status_code=500, detail="Failed to create announcement")

    return _to_api_shape(created)


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    title: Optional[str] = Query(None),
    message: Optional[str] = Query(None),
    expires_at: Optional[str] = Query(None),
    starts_at: Optional[str] = Query(None),
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Update an existing announcement."""
    _ensure_authenticated_teacher(teacher_username)

    try:
        oid = ObjectId(announcement_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid announcement id") from exc

    existing = announcements_collection.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="Announcement not found")

    updated_title = title.strip() if title is not None else existing["title"]
    updated_message = message.strip() if message is not None else existing["message"]

    if not updated_title or not updated_message:
        raise HTTPException(status_code=400, detail="title and message are required")

    final_starts_raw = starts_at if starts_at is not None else existing.get("starts_at")
    final_expires_raw = expires_at if expires_at is not None else existing.get("expires_at")

    parsed_start = _parse_date(final_starts_raw, "starts_at")
    parsed_expires = _parse_date(final_expires_raw, "expires_at")
    if parsed_expires is None:
        raise HTTPException(status_code=400, detail="expires_at is required")

    if parsed_start and parsed_expires < parsed_start:
        raise HTTPException(status_code=400, detail="expires_at cannot be earlier than starts_at")

    update_doc = {
        "title": updated_title,
        "message": updated_message,
        "starts_at": parsed_start.isoformat() if parsed_start else None,
        "expires_at": parsed_expires.isoformat()
    }

    announcements_collection.update_one({"_id": oid}, {"$set": update_doc})
    updated = announcements_collection.find_one({"_id": oid})
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update announcement")

    return _to_api_shape(updated)


@router.delete("/{announcement_id}", response_model=Dict[str, str])
def delete_announcement(
    announcement_id: str,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, str]:
    """Delete an announcement."""
    _ensure_authenticated_teacher(teacher_username)

    try:
        oid = ObjectId(announcement_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid announcement id") from exc

    result = announcements_collection.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted"}
