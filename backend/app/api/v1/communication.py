"""Employee Communication & Announcement System (MySQL-backed, RBAC-enforced)."""
import os
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Form, File, UploadFile, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.identity import User
from app.models.support import AuditLog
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
    db.add(AuditLog(user_id=current_user.id, action="COMM_CHANNEL", entity_type="channel", entity_id=cid, details={"name": name, "description": payload.get("description", "")}))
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
        d = r.details or {}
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
            details={
                "channel_id": channel_id,
                "channel_name": channel_name,
                "title": title.strip(),
                "content": content.strip(),
                "author": current_user.email,
                "department": next(iter(roles), "Management"),
                "image_path": image_path_str,
                "published_at": datetime.now(timezone.utc).isoformat(),
            },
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
                details={
                    "title": title.strip(),
                    "channel_id": channel_id,
                    "channel_name": channel_name,
                    "author": current_user.email,
                    "read": False,
                },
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
    c = AuditLog(user_id=current_user.id, action="COMM_COMMENT", entity_type="announcement", entity_id=ann_id, details={"author": current_user.email, "content": content})
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "author": current_user.email, "content": content, "created_at": str(c.created_at)}
