"""Employee Communication & Announcement System (MySQL-backed, RBAC-enforced)."""
import os
import json
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Form, File, UploadFile, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.identity import User, AuditLog
from app.api.v1.auth import get_current_user

router = APIRouter()

PUBLISH_ROLES = {
    "Founder",
    "Super Admin",
    "System Admin",
    "HR Manager",
    "HR",
    "Branch Manager",
    "Project Manager",
    "Sales Manager",
    "Team Lead",
    "Team Leader",
}

DEFAULT_CHANNELS = [
    {"id": "ch-general", "name": "general", "description": "Company-wide announcements & updates"},
    {"id": "ch-hr", "name": "hr-updates", "description": "People operations, policies & payroll"},
    {"id": "ch-eng", "name": "engineering", "description": "Tech, deployments & sprint updates"},
    {"id": "ch-sales", "name": "sales-deals", "description": "Client wins & pipeline highlights"},
]


def _dump(d: dict) -> str:
    return json.dumps(d)


def _load(val) -> dict:
    if isinstance(val, dict):
        return val
    if isinstance(val, str) and val.strip():
        try:
            return json.loads(val)
        except Exception:
            return {}
    return {}


def _user_roles(user: User) -> set[str]:
    return {ur.role.name for ur in user.roles} if getattr(user, "roles", None) else set()


def _require_internal_employee(user: User) -> set[str]:
    roles = _user_roles(user)
    if "Client" in roles and not (roles & PUBLISH_ROLES):
        raise HTTPException(status_code=403, detail="Clients cannot access internal employee announcements")
    return roles


@router.get("/channels")
def list_channels(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    custom = (
        db.query(AuditLog)
        .filter(AuditLog.action == "COMM_CHANNEL")
        .order_by(AuditLog.created_at.asc())
        .all()
    )
    items = list(DEFAULT_CHANNELS)
    for c in custom:
        details = c.details or {}
        items.append({"id": c.entity_id, "name": details.get("name", "channel"), "description": details.get("description", "")})
    return {"items": items}


@router.post("/channels")
def create_channel(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    roles = _require_internal_employee(current_user)
    if not (roles & PUBLISH_ROLES):
        raise HTTPException(status_code=403, detail="Not authorized to create channels")
    name = (payload.get("name") or "").strip().lower().replace(" ", "-")
    if not name:
        raise HTTPException(status_code=422, detail="Channel name is required")
    cid = f"ch-{uuid.uuid4().hex[:8]}"
    db.add(AuditLog(user_id=current_user.id, action="COMM_CHANNEL", entity_type="channel", entity_id=cid, details=_dump({"name": name, "description": payload.get("description", "")})))
    db.commit()
    return {"id": cid, "name": name, "description": payload.get("description", "")}


@router.get("/announcements")
def list_announcements(
    channel_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_internal_employee(current_user)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "COMM_ANNOUNCEMENT")
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    items = []
    for r in rows:
        d = _load(r.details)
        if channel_id and channel_id != "all" and d.get("channel_id") != channel_id:
            continue
        comments_count = (
            db.query(AuditLog)
            .filter(AuditLog.action == "COMM_COMMENT", AuditLog.entity_id == r.entity_id)
            .count()
        )
        items.append({
            "id": r.entity_id,
            "channel_id": d.get("channel_id", "ch-general"),
            "channel_name": d.get("channel_name", "general"),
            "title": d.get("title", ""),
            "content": d.get("content", ""),
            "author": d.get("author", ""),
            "department": d.get("department", "Management"),
            "has_image": bool(d.get("image_path")),
            "comments_count": comments_count,
            "date": str(r.created_at),
            "isPinned": bool(d.get("is_pinned", False)),
        })
    return {"items": items}


@router.post("/announcements", status_code=201)
async def create_announcement(
    title: str = Form(...),
    content: str = Form(...),
    channel_id: str = Form("ch-general"),
    channel_name: str = Form("general"),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    roles = _require_internal_employee(current_user)
    if not (roles & PUBLISH_ROLES):
        raise HTTPException(status_code=403, detail="Only Founder, Super Admin, HR, Manager, or Team Lead can publish announcements")
    if not title.strip() or not content.strip():
        raise HTTPException(status_code=422, detail="Title and content are required")

    image_path_str = None
    if image and image.filename:
        ext = os.path.splitext(image.filename)[1].lower()
        if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(status_code=422, detail="Only PNG, JPG, JPEG, or WebP images are allowed")
        raw = await image.read(5 * 1024 * 1024 + 1)
        if not raw or len(raw) > 5 * 1024 * 1024:
            raise HTTPException(status_code=422, detail="Image must be non-empty and <= 5MB")
        valid_sig = (
            (ext == ".png" and raw.startswith(b"\x89PNG\r\n\x1a\n"))
            or (ext in {".jpg", ".jpeg"} and raw.startswith(b"\xff\xd8\xff"))
            or (ext == ".webp" and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")
        )
        if not valid_sig:
            raise HTTPException(status_code=422, detail="Image content does not match declared PNG/JPG/WebP signature")
        up_dir = Path("uploads") / "announcements"
        up_dir.mkdir(parents=True, exist_ok=True)
        p = up_dir / f"{uuid.uuid4().hex}{ext}"
        p.write_bytes(raw)
        image_path_str = str(p)

    ann_id = f"ann-{uuid.uuid4().hex[:10]}"
    try:
        db.add(AuditLog(
            user_id=current_user.id,
            action="COMM_ANNOUNCEMENT",
            entity_type="announcement",
            entity_id=ann_id,
            details=_dump({
                "channel_id": channel_id,
                "channel_name": channel_name,
                "title": title.strip(),
                "content": content.strip(),
                "author": current_user.email,
                "department": next(iter(roles), "Management"),
                "image_path": image_path_str,
                "published_at": datetime.now(timezone.utc).isoformat(),
            }),
        ))
        # Resolve all active internal employee recipients (exclude Client-only accounts)
        all_users = db.query(User).filter(User.is_active == True).all()
        notified_count = 0
        for u in all_users:
            u_roles = _user_roles(u)
            if "Client" in u_roles and not (u_roles & PUBLISH_ROLES):
                continue
            db.add(AuditLog(
                user_id=u.id,
                action="COMM_NOTIFICATION",
                entity_type="announcement",
                entity_id=ann_id,
                details=_dump({
                    "title": title.strip(),
                    "channel_id": channel_id,
                    "channel_name": channel_name,
                    "author": current_user.email,
                    "read": False,
                }),
            ))
            notified_count += 1
        db.commit()
    except Exception:
        db.rollback()
        if image_path_str:
            Path(image_path_str).unlink(missing_ok=True)
        raise

    return {"id": ann_id, "title": title.strip(), "channel_id": channel_id, "notified_employees": notified_count}


@router.get("/announcements/{ann_id}/image")
def get_announcement_image(ann_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    row = db.query(AuditLog).filter(AuditLog.action == "COMM_ANNOUNCEMENT", AuditLog.entity_id == ann_id).first()
    if not row or not (row.details or {}).get("image_path"):
        raise HTTPException(status_code=404, detail="Announcement image not found")
    p = Path(row.details["image_path"])
    if not p.exists():
        raise HTTPException(status_code=404, detail="Image file missing on disk")
    return FileResponse(path=str(p), filename=p.name)


@router.get("/announcements/{ann_id}/comments")
def list_comments(ann_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "COMM_COMMENT", AuditLog.entity_id == ann_id)
        .order_by(AuditLog.created_at.asc())
        .all()
    )
    return {"items": [{"id": r.id, "author": (r.details or {}).get("author", ""), "content": (r.details or {}).get("content", ""), "created_at": str(r.created_at)} for r in rows]}


@router.post("/announcements/{ann_id}/comments", status_code=201)
def add_comment(ann_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    content = (payload.get("content") or "").strip()
    if not content:
        raise HTTPException(status_code=422, detail="Comment content is required")
    c = AuditLog(user_id=current_user.id, action="COMM_COMMENT", entity_type="announcement", entity_id=ann_id, details=_dump({"author": current_user.email, "content": content}))
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "author": current_user.email, "content": content, "created_at": str(c.created_at)}


# ==============================================================================
# PRIVATE EMPLOYEE CHANNELS (Strictly isolated: NO Founder/HR/Admin bypass)
# ==============================================================================

def _get_private_channel_row(db: Session, channel_id: str) -> Optional[AuditLog]:
    return (
        db.query(AuditLog)
        .filter(AuditLog.action == "PRIVATE_CHANNEL", AuditLog.entity_id == channel_id)
        .first()
    )


def _require_channel_member(db: Session, channel_id: str, user: User) -> tuple[AuditLog, dict]:
    _require_internal_employee(user)
    row = _get_private_channel_row(db, channel_id)
    if not row:
        raise HTTPException(status_code=404, detail="Private channel not found")
    d = row.details or {}
    if d.get("deleted"):
        raise HTTPException(status_code=404, detail="Private channel not found")
    members = set(d.get("member_ids", []))
    if user.id != d.get("owner_id") and user.id not in members:
        raise HTTPException(status_code=404, detail="Private channel not found")
    return row, d


@router.get("/private-channels")
def list_private_channels(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    rows = db.query(AuditLog).filter(AuditLog.action == "PRIVATE_CHANNEL").order_by(AuditLog.created_at.desc()).all()
    items = []
    for r in rows:
        d = _load(r.details)
        if d.get("deleted"):
            continue
        members = set(d.get("member_ids", []))
        if current_user.id == d.get("owner_id") or current_user.id in members:
            items.append({
                "id": r.entity_id,
                "name": d.get("name", ""),
                "description": d.get("description", ""),
                "owner_id": d.get("owner_id"),
                "member_count": len(members),
                "is_owner": current_user.id == d.get("owner_id"),
            })
    return {"items": items}


@router.post("/private-channels", status_code=201)
def create_private_channel(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_internal_employee(current_user)
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="Channel name is required")
    cid = f"pch-{uuid.uuid4().hex[:10]}"
    details = {
        "name": name,
        "description": (payload.get("description") or "").strip(),
        "owner_id": current_user.id,
        "owner_email": current_user.email,
        "member_ids": [current_user.id],
        "deleted": False,
    }
    db.add(AuditLog(user_id=current_user.id, action="PRIVATE_CHANNEL", entity_type="private_channel", entity_id=cid, details=_dump(details)))
    db.commit()
    return {"id": cid, "name": name, "owner_id": current_user.id, "member_ids": [current_user.id]}


@router.get("/private-channels/{channel_id}")
def get_private_channel(channel_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _, d = _require_channel_member(db, channel_id, current_user)
    return {"id": channel_id, "name": d.get("name"), "description": d.get("description"), "owner_id": d.get("owner_id"), "member_ids": d.get("member_ids", [])}


@router.post("/private-channels/{channel_id}/members")
def add_private_channel_member(channel_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    row, d = _require_channel_member(db, channel_id, current_user)
    if current_user.id != d.get("owner_id"):
        raise HTTPException(status_code=403, detail="Only the channel owner can add members")
    target_id = (payload.get("user_id") or "").strip()
    target = db.query(User).filter(User.id == target_id, User.is_active == True).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target employee user not found")
    t_roles = _user_roles(target)
    if "Client" in t_roles and not (t_roles & PUBLISH_ROLES):
        raise HTTPException(status_code=422, detail="Client accounts cannot be added to private employee channels")
    members = list(dict.fromkeys([*d.get("member_ids", []), target.id]))
    row.details = {**d, "member_ids": members}
    db.commit()
    return {"channel_id": channel_id, "member_ids": members}


@router.delete("/private-channels/{channel_id}/members/{user_id}")
def remove_private_channel_member(channel_id: str, user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    row, d = _require_channel_member(db, channel_id, current_user)
    if current_user.id != d.get("owner_id") and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Only the channel owner can remove other members")
    members = [m for m in d.get("member_ids", []) if m != user_id]
    row.details = {**d, "member_ids": members}
    db.commit()
    return {"channel_id": channel_id, "member_ids": members}


@router.delete("/private-channels/{channel_id}")
def delete_private_channel(channel_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    row, d = _require_channel_member(db, channel_id, current_user)
    if current_user.id != d.get("owner_id"):
        raise HTTPException(status_code=403, detail="Only the channel owner can delete this channel")
    row.details = {**d, "deleted": True}
    db.commit()
    return {"channel_id": channel_id, "deleted": True}


@router.get("/private-channels/{channel_id}/messages")
def list_private_channel_messages(channel_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_channel_member(db, channel_id, current_user)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "PRIVATE_CHANNEL_MSG", AuditLog.entity_id == channel_id)
        .order_by(AuditLog.created_at.asc())
        .all()
    )
    items = []
    for r in rows:
        md = r.details or {}
        if md.get("deleted"):
            continue
        items.append({
            "id": r.id,
            "channel_id": channel_id,
            "sender_id": r.user_id,
            "sender_email": md.get("sender_email", ""),
            "content": md.get("content", ""),
            "media_type": md.get("media_type"),
            "has_media": bool(md.get("media_path")),
            "created_at": str(r.created_at),
        })
    return {"items": items}


@router.post("/private-channels/{channel_id}/messages", status_code=201)
async def send_private_channel_message(
    channel_id: str,
    content: str = Form(""),
    media: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_channel_member(db, channel_id, current_user)
    if not content.strip() and not (media and media.filename):
        raise HTTPException(status_code=422, detail="Message text or media file is required")
    media_path_str = None
    media_type = None
    if media and media.filename:
        ext = os.path.splitext(media.filename)[1].lower()
        img_exts = {".png", ".jpg", ".jpeg", ".webp"}
        vid_exts = {".mp4", ".webm", ".mov"}
        if ext not in img_exts and ext not in vid_exts:
            raise HTTPException(status_code=422, detail="Only PNG/JPG/WebP images or MP4/WebM/MOV videos are allowed")
        max_bytes = 25 * 1024 * 1024 if ext in vid_exts else 5 * 1024 * 1024
        raw = await media.read(max_bytes + 1)
        if not raw or len(raw) > max_bytes:
            raise HTTPException(status_code=422, detail="Media file exceeds allowed size limit")
        media_type = "video" if ext in vid_exts else "image"
        up_dir = Path("uploads") / "private_channels" / channel_id
        up_dir.mkdir(parents=True, exist_ok=True)
        p = up_dir / f"{uuid.uuid4().hex}{ext}"
        p.write_bytes(raw)
        media_path_str = str(p)
    msg = AuditLog(
        user_id=current_user.id,
        action="PRIVATE_CHANNEL_MSG",
        entity_type="private_channel",
        entity_id=channel_id,
        details=_dump({"sender_email": current_user.email, "content": content.strip(), "media_type": media_type, "media_path": media_path_str, "deleted": False}),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {"id": msg.id, "channel_id": channel_id, "content": content.strip(), "media_type": media_type, "has_media": bool(media_path_str)}


@router.get("/private-channels/{channel_id}/messages/{msg_id}/media")
def get_private_channel_media(channel_id: str, msg_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_channel_member(db, channel_id, current_user)
    row = db.query(AuditLog).filter(AuditLog.id == msg_id, AuditLog.action == "PRIVATE_CHANNEL_MSG", AuditLog.entity_id == channel_id).first()
    if not row or not (row.details or {}).get("media_path"):
        raise HTTPException(status_code=404, detail="Media not found")
    p = Path(row.details["media_path"])
    if not p.exists():
        raise HTTPException(status_code=404, detail="Media file missing on disk")
    return FileResponse(path=str(p), filename=p.name)
