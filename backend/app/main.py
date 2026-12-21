import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.core.security import decode_token
from app.database.session import engine, Base, validate_production_database
import app.models # Ensure all models are registered

from app.api.v1 import (
    auth, companies, employees, dashboard, crm, projects, hrms, attendance,
    leaves, performance, hr_analytics, ai, finance, support, procurement, inventory, automation, data_feeding, communication
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Enforce production database safety (blocks startup if production lacks verified MySQL)
    validate_production_database()
    # In development/test mode, ensure all schema tables exist
    # In production, schema is managed strictly via Alembic migrations (alembic upgrade head)
    if settings.ENVIRONMENT != "production":
        Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Unified Enterprise Resource Planning & OpenAI AI Agent Platform",
    lifespan=lifespan
)

# CORS configuration with explicit allowlist for the stable HUMEEN demo frontend origin
allowed_origins = [
    "https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app",
]
if os.getenv("FRONTEND_ORIGINS"):
    allowed_origins.extend([o.strip() for o in os.getenv("FRONTEND_ORIGINS", "").split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Branch-Id"],
)

@app.middleware("http")
async def enforce_demo_viewer_readonly(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.url.path not in (
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
    ):
        auth_header = request.headers.get("authorization") or ""
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            payload = decode_token(token)
            if payload and payload.get("type") == "access":
                roles = payload.get("roles") or []
                if "DEMO_VIEWER" in roles and "Founder" not in roles and "Super Admin" not in roles:
                    return JSONResponse(
                        status_code=403,
                        content={"detail": "Access denied: DEMO_VIEWER account is strictly read-only"},
                    )
    return await call_next(request)

# Healthcheck
@app.get("/health", tags=["System"])
@app.get("/api/v1/health", tags=["System"])
def healthcheck():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT
    }


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[WebSocket, dict] = {}

    async def connect(self, websocket: WebSocket, user_id: str, roles: set[str]):
        await websocket.accept()
        self.active_connections[websocket] = {"user_id": user_id, "roles": roles}

    def disconnect(self, websocket: WebSocket):
        self.active_connections.pop(websocket, None)

    async def broadcast(self, message: str, target_user_id: str | None = None, target_roles: set[str] | None = None):
        for conn, meta in list(self.active_connections.items()):
            if target_user_id and meta.get("user_id") != target_user_id:
                continue
            if target_roles and not (meta.get("roles", set()) & target_roles):
                continue
            try:
                await conn.send_text(message)
            except Exception:
                self.disconnect(conn)


ws_manager = ConnectionManager()


@app.websocket("/ws/updates")
async def websocket_updates(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if not token:
        auth_hdr = websocket.headers.get("authorization") or ""
        if auth_hdr.lower().startswith("bearer "):
            token = auth_hdr.split(" ", 1)[1].strip()
    payload = decode_token(token) if token else None
    if not payload or payload.get("type") != "access" or not payload.get("sub"):
        await websocket.close(code=1008)
        return
    user_id = str(payload["sub"])
    roles = set(payload.get("roles") or [])
    await ws_manager.connect(websocket, user_id=user_id, roles=roles)
    try:
        while True:
            data = await websocket.receive_text()
            # Scope echo/updates to the authenticated user's own connections (never leak to other users)
            await ws_manager.broadcast(data, target_user_id=user_id)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

# Register API v1 Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication & Access"])
app.include_router(companies.router, prefix="/api/v1", tags=["Company & Branches"])
app.include_router(employees.router, prefix="/api/v1", tags=["Employees & HRMS"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["Executive Dashboard"])
app.include_router(crm.router, prefix="/api/v1/crm", tags=["CRM & Sales"])
app.include_router(projects.router, prefix="/api/v1", tags=["Projects, Tasks & Work Reports"])
app.include_router(hrms.router, prefix="/api/v1/hr", tags=["HRMS & Recruitment"])
app.include_router(attendance.router, prefix="/api/v1/attendance", tags=["Attendance & Shifts"])
app.include_router(leaves.router, prefix="/api/v1/leaves", tags=["Leave Management"])
app.include_router(performance.router, prefix="/api/v1/performance", tags=["Performance & Appraisals"])
app.include_router(hr_analytics.router, prefix="/api/v1/hr/analytics", tags=["HR Analytics & Overview"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["AI Foundation & Multi-Agent"])
app.include_router(finance.router, prefix="/api/v1/finance", tags=["Finance & Accounts"])
app.include_router(support.router, prefix="/api/v1/support", tags=["Support Desk & SLAs"])
app.include_router(procurement.router, prefix="/api/v1/procurement", tags=["Procurement & Orders"])
app.include_router(inventory.router, prefix="/api/v1/inventory", tags=["Inventory & Assets"])
app.include_router(automation.router, prefix="/api/v1/automation", tags=["Global Automation"])
app.include_router(data_feeding.router, prefix="/api/v1/data-feeding", tags=["Super Admin Data Feeding"])
app.include_router(communication.router, prefix="/api/v1/communication", tags=["Communication & Announcements"])


@app.get("/health/live", tags=["System"])
def health_live():
    return {"status": "alive"}


@app.get("/health/ready", tags=["System"])
def health_ready():
    from sqlalchemy import text
    from app.database.session import SessionLocal
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    finally:
        db.close()
