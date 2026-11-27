import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class PerformanceCycle(Base):
    __tablename__ = "performance_cycles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(100), nullable=False)  # e.g., "Q4 2026 Annual Appraisal"
    cycle_type = Column(String(30), default="Quarterly")  # Quarterly, Annual
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(30), default="Active")  # Draft, Active, Reviewing, Closed
    created_at = Column(DateTime, default=utc_now)

    goals = relationship("PerformanceGoal", back_populates="cycle", cascade="all, delete-orphan")
    reviews = relationship("EmployeeReview", back_populates="cycle", cascade="all, delete-orphan")

class KPI(Base):
    __tablename__ = "kpis"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    target_metric = Column(String(100), nullable=True)
    weightage = Column(Integer, default=20)  # Percentage

class PerformanceGoal(Base):
    __tablename__ = "performance_goals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    cycle_id = Column(String(36), ForeignKey("performance_cycles.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    kpi_id = Column(String(36), ForeignKey("kpis.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    target_value = Column(String(100), nullable=True)
    achieved_value = Column(String(100), nullable=True)
    status = Column(String(30), default="In Progress")  # Not Started, In Progress, Achieved, Missed
    due_date = Column(Date, nullable=True)

    cycle = relationship("PerformanceCycle", back_populates="goals")

class EmployeeReview(Base):
    __tablename__ = "employee_reviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    cycle_id = Column(String(36), ForeignKey("performance_cycles.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_type = Column(String(30), default="Manager")  # Self, Manager, Peer
    self_score = Column(Numeric(3, 1), default=0.0)  # out of 5.0
    manager_score = Column(Numeric(3, 1), default=0.0)  # out of 5.0
    final_rating = Column(String(30), default="Meets Expectations")  # Outstanding, Exceeds, Meets, Needs Improvement
    strengths = Column(Text, nullable=True)
    areas_for_improvement = Column(Text, nullable=True)
    status = Column(String(30), default="Draft")  # Draft, Submitted, Finalized
    promotion_recommendation = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

    cycle = relationship("PerformanceCycle", back_populates="reviews")

class ImprovementPlan(Base):
    __tablename__ = "improvement_plans"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    mentor_id = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(150), nullable=False)
    objectives = Column(Text, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(30), default="Active")  # Active, Completed, Unsuccessful
    created_at = Column(DateTime, default=utc_now)
