import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.database.session import engine, Base, validate_production_database
import app.models # Ensure all models are registered

from app.api.v1 import (
    auth, companies, employees, dashboard, crm, projects, hrms, attendance,
    leaves, performance, hr_analytics, ai, finance, support, procurement, inventory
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

# CORS configuration with explicit allowlist for HUMEEN demo frontend origins
# Wildcard regex removed per security requirements: origins must be explicitly verified
allowed_origins = [
    "https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app",
    "https://humeen-s-project-59ogjgmqd-deepakumar1.vercel.app",
    "https://humeen-s-project-aaocfhrm4-deepakumar1.vercel.app",
    "https://humeen-s-project-deepakumar1.vercel.app",
    "https://humeen-s-project.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if os.getenv("FRONTEND_ORIGINS"):
    allowed_origins.extend([o.strip() for o in os.getenv("FRONTEND_ORIGINS", "").split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
