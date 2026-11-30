import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Text, Numeric, Integer
from sqlalchemy.orm import relationship
from app.database.session import Base

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)

class Company(Base):
    __tablename__ = "companies"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    default_currency = Column(String(10), default="INR")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    branches = relationship("Branch", back_populates="company", cascade="all, delete-orphan")
    departments = relationship("Department", back_populates="company", cascade="all, delete-orphan")
    legal_entities = relationship("LegalEntity", back_populates="company", cascade="all, delete-orphan")

class LegalEntity(Base):
    __tablename__ = "legal_entities"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    tax_number = Column(String(50), nullable=True) # GSTIN / PAN
    created_at = Column(DateTime, default=utc_now)

    company = relationship("Company", back_populates="legal_entities")

class Branch(Base):
    __tablename__ = "branches"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(50), nullable=False) # e.g. "Chennai", "Coimbatore"
    code = Column(String(20), nullable=False) # e.g. "CHN", "CBE"
    address = Column(String(255), nullable=True)
    manager_id = Column(String(36), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    company = relationship("Company", back_populates="branches")
    departments = relationship("Department", back_populates="branch")
    employees = relationship("Employee", back_populates="branch")

class Department(Base):
    __tablename__ = "departments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(100), nullable=False) # Engineering, Sales, HR, Finance, Operations
    code = Column(String(30), nullable=False)
    head_id = Column(String(36), nullable=True)
    cost_center = Column(String(50), nullable=True)
    budget = Column(Numeric(14, 2), default=0.0)
    employee_capacity = Column(Integer, default=50)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    company = relationship("Company", back_populates="departments")
    branch = relationship("Branch", back_populates="departments")
    designations = relationship("Designation", back_populates="department")
    employees = relationship("Employee", back_populates="department")

class Designation(Base):
    __tablename__ = "designations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(100), nullable=False)
    level = Column(String(30), default="Junior") # Junior, Mid, Senior, Lead, Director
    created_at = Column(DateTime, default=utc_now)

    department = relationship("Department", back_populates="designations")
    employees = relationship("Employee", back_populates="designation")
