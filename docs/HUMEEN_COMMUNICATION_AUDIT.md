# HUMEEN OS — Communication & Announcements Audit (`d777da7`)

## Existing (`d777da7`)
- `GET/POST /api/v1/communication/announcements` (MySQL-backed via `AuditLog`, magic-byte image upload, `COMM_NOTIFICATION` to all active internal employees, Client `403`).
- `GET/POST /api/v1/communication/announcements/{ann_id}/comments`.

## Missing / Gaps Identified
1. **Strict Separation**: `CommunicationPage.tsx` still mixes channel list with announcements.
2. **Private Channels**: No `private-channels` endpoints with creator-only ownership, strict membership isolation (blocking Founder/HR/Super Admin unless explicitly added), member add/remove, soft-delete, or text/image/video group chat.
