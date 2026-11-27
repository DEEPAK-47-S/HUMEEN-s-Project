from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class EmployeeCreate(BaseModel):
    user_id: Optional[str] = None
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    designation_id: Optional[str] = None
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    date_of_joining: Optional[date] = None
    status: str = "Active"

class EmployeeResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    designation_id: Optional[str] = None
    employee_code: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    date_of_joining: Optional[date] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
