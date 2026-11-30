import pytest
from app.database.session import SessionLocal
from app.services.employee_id_service import generate_branch_employee_id, generate_branch_login_identifier, clean_username_for_login
from app.models.employee import Employee
from app.models.core import Branch, Company

def test_branch_employee_id_formatting_and_sequencing():
    db = SessionLocal()
    try:
        # Ensure branches CH and CBE exist in DB
        company = db.query(Company).first()
        if not company:
            company = Company(name="Humeen Inc", code="HUM")
            db.add(company)
            db.commit()

        ch_branch = db.query(Branch).filter(Branch.code == "CH").first()
        if not ch_branch:
            ch_branch = Branch(name="Chennai", code="CH", company_id=company.id)
            db.add(ch_branch)

        cbe_branch = db.query(Branch).filter(Branch.code == "CBE").first()
        if not cbe_branch:
            cbe_branch = Branch(name="Coimbatore", code="CBE", company_id=company.id)
            db.add(cbe_branch)
        db.commit()

        # 1. Test clean username conversion
        assert clean_username_for_login("Deepak", "S") == "deepak"
        assert clean_username_for_login("Ram Kumar", "K") == "ramkumar"

        # 2. Test branch login identifier generation
        login_ch = generate_branch_login_identifier(db, "Deepak", "S", "CH")
        assert login_ch == "deepak@humeench.com"

        login_cbe = generate_branch_login_identifier(db, "Deepak", "S", "CBE")
        assert login_cbe == "deepak@humeencbe.com"

        # 3. Test branch employee ID generation format
        emp_id_ch1 = generate_branch_employee_id(db, "CH")
        assert emp_id_ch1.startswith("CH-")
        assert len(emp_id_ch1) == 9 # CH-000001

        emp_id_cbe1 = generate_branch_employee_id(db, "CBE")
        assert emp_id_cbe1.startswith("CBE-")
        assert len(emp_id_cbe1) == 10 # CBE-000001
    finally:
        db.close()
