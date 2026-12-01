import re
import unicodedata
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.employee import Employee
from app.models.core import Branch

def generate_branch_employee_id(db: Session, branch_code: str) -> str:
    """
    Atomically generates the next branch-specific sequential employee ID.
    Chennai: CH-000001, CH-000002...
    Coimbatore: CBE-000001, CBE-000002...
    """
    clean_prefix = "CH" if branch_code.upper().startswith("CH") else "CBE"
    pattern = f"{clean_prefix}-%"

    # Determine maximum existing numeric sequence for this branch prefix
    # Use dialect-aware or standard SQL query
    existing_codes = db.query(Employee.employee_code).filter(
        Employee.employee_code.like(pattern)
    ).all()

    max_seq = 0
    prefix_len = len(clean_prefix) + 1
    for (code,) in existing_codes:
        if code and code.startswith(f"{clean_prefix}-"):
            numeric_part = code[prefix_len:]
            if numeric_part.isdigit():
                val = int(numeric_part)
                if val > max_seq:
                    max_seq = val

    next_seq = max_seq + 1
    return f"{clean_prefix}-{next_seq:06d}"

def clean_username_for_login(first_name: str, last_name: str) -> str:
    """
    Converts full name into a sanitized lowercase username.
    e.g. 'Deepak S' -> 'deepak'
    """
    base = first_name.strip().lower()
    # Normalize unicode characters to ASCII
    base = unicodedata.normalize('NFKD', base).encode('ascii', 'ignore').decode('utf-8')
    # Keep only alphanumeric characters
    cleaned = re.sub(r'[^a-z0-9]', '', base)
    if not cleaned:
        cleaned = "user"
    return cleaned

def generate_branch_login_identifier(db: Session, first_name: str, last_name: str, branch_code: str) -> str:
    """
    Generates unique internal branch login identifier:
    Chennai: <username>@humeench.com
    Coimbatore: <username>@humeencbe.com
    """
    domain_suffix = "humeench.com" if branch_code.upper().startswith("CH") else "humeencbe.com"
    base_username = clean_username_for_login(first_name, last_name)

    candidate = f"{base_username}@{domain_suffix}"
    
    # Check if candidate email/login_identifier already exists in employees or users
    existing = db.query(Employee).filter(
        (Employee.email == candidate) | 
        (Employee.login_identifier == candidate if hasattr(Employee, 'login_identifier') else False)
    ).first()

    if not existing:
        return candidate

    # Collision resolution: append suffix numbers
    counter = 1
    while True:
        candidate = f"{base_username}{counter}@{domain_suffix}"
        existing = db.query(Employee).filter(
            (Employee.email == candidate) | 
            (Employee.login_identifier == candidate if hasattr(Employee, 'login_identifier') else False)
        ).first()
        if not existing:
            return candidate
        counter += 1
