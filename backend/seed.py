import os
import sys
from datetime import date
from dotenv import load_dotenv

# Ensure parent directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

from app.database.session import SessionLocal, engine, Base
import app.models  # noqa: F401
from app.models.core import Company, Branch, Department
from app.models.identity import User, Role, Permission, UserRole, RolePermission
from app.models.employee import Employee, EmployeeProfile
from app.core.security import get_password_hash


def seed_database():
    """
    Idempotent database seeder for HUMEEN OS.
    Requires explicit SEED_FOUNDER_PASSWORD and SEED_STAFF_PASSWORD in production.
    """
    env = os.getenv("ENVIRONMENT", "development").lower()

    if env == "production":
        founder_password = os.getenv("SEED_FOUNDER_PASSWORD")
        staff_password = os.getenv("SEED_STAFF_PASSWORD")
        if not founder_password or not staff_password:
            raise ValueError(
                "CRITICAL SECURITY ERROR: In production environment, SEED_FOUNDER_PASSWORD and "
                "SEED_STAFF_PASSWORD must be explicitly provided via secure environment secrets. "
                "Seeding with default fallback credentials is strictly prohibited."
            )
    else:
        founder_password = os.getenv("SEED_FOUNDER_PASSWORD") or "founder12345"
        staff_password = os.getenv("SEED_STAFF_PASSWORD") or "humeen12345"

    print("Initializing Database tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Seed Roles
        role_names = [
            "Founder",
            "Super Admin",
            "Branch Manager",
            "HR Manager",
            "Finance Manager",
            "Sales Manager",
            "Sales Executive",
            "Project Manager",
            "Team Lead",
            "Employee",
            "Client",
        ]
        created_roles = {}
        for r_name in role_names:
            role = db.query(Role).filter(Role.name == r_name).first()
            if not role:
                role = Role(name=r_name, description=f"Default {r_name} system role")
                db.add(role)
                db.flush()
                print(f"Created Role: {r_name}")
            created_roles[r_name] = role

        # 2. Seed Permissions
        permissions_data = [
            ("company.view", "company", "View company details"),
            ("company.manage", "company", "Manage company & branches"),
            ("employees.view", "hr", "View employees"),
            ("employees.manage", "hr", "Create & edit employees"),
            ("attendance.view", "attendance", "View attendance records"),
            ("attendance.approve", "attendance", "Approve attendance records"),
            ("finance.view", "finance", "View financial records"),
            ("finance.approve", "finance", "Approve invoices & payments"),
            ("ai.founder_access", "ai", "Exclusive Founder AI Command Center access"),
        ]
        for code, module, desc in permissions_data:
            perm = db.query(Permission).filter(Permission.code == code).first()
            if not perm:
                perm = Permission(code=code, module=module, description=desc)
                db.add(perm)
                db.flush()

            existing_rp = db.query(RolePermission).filter(
                RolePermission.role_id == created_roles["Founder"].id,
                RolePermission.permission_id == perm.id,
            ).first()
            if not existing_rp:
                db.add(RolePermission(role_id=created_roles["Founder"].id, permission_id=perm.id))

        # 3. Seed Company
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        if not company:
            company = Company(name="Humeen Technologies Private Limited", code="HUMEEN", default_currency="INR")
            db.add(company)
            db.flush()
            print("Created Company: Humeen Technologies")

        # 4. Seed Branches (Chennai & Coimbatore)
        chennai_branch = db.query(Branch).filter(Branch.code == "CHN", Branch.company_id == company.id).first()
        if not chennai_branch:
            chennai_branch = Branch(
                company_id=company.id,
                name="Chennai Branch",
                code="CHN",
                address="OMR IT Corridor, Chennai, Tamil Nadu, India",
                is_active=True,
            )
            db.add(chennai_branch)
            db.flush()
            print("Created Branch: Chennai Branch")

        cbe_branch = db.query(Branch).filter(Branch.code == "CBE", Branch.company_id == company.id).first()
        if not cbe_branch:
            cbe_branch = Branch(
                company_id=company.id,
                name="Coimbatore Branch",
                code="CBE",
                address="Avinashi Road, Coimbatore, Tamil Nadu, India",
                is_active=True,
            )
            db.add(cbe_branch)
            db.flush()
            print("Created Branch: Coimbatore Branch")

        # 5. Seed Departments
        dept_names = [
            ("Engineering & AI", "ENG"),
            ("Sales & Marketing", "SALES"),
            ("Human Resources", "HR"),
            ("Finance & Accounts", "FIN"),
            ("Operations", "OPS"),
        ]
        created_depts = {}
        for d_name, d_code in dept_names:
            dept = db.query(Department).filter(Department.code == d_code, Department.company_id == company.id).first()
            if not dept:
                dept = Department(company_id=company.id, branch_id=chennai_branch.id, name=d_name, code=d_code)
                db.add(dept)
                db.flush()
                print(f"Created Department: {d_name}")
            created_depts[d_code] = dept

        # 6. Seed Founder User (Primary & Demo Aliases)
        founder_accounts = [
            ("founder@humeen.com", founder_password, "HUM-001", "Founder", "Humeen"),
            ("deepak@humeen.com", "Admin@123", "HUM-000", "Deepak", "Founder"),
        ]
        for f_email, f_pwd, f_code, f_first, f_last in founder_accounts:
            founder_user = db.query(User).filter(User.email == f_email).first()
            if not founder_user:
                founder_user = User(
                    email=f_email,
                    password_hash=get_password_hash(f_pwd),
                    default_branch_id=chennai_branch.id,
                    is_active=True,
                )
                db.add(founder_user)
                db.flush()

                db.add(UserRole(user_id=founder_user.id, role_id=created_roles["Founder"].id, branch_id=None))

                founder_emp = Employee(
                    user_id=founder_user.id,
                    branch_id=chennai_branch.id,
                    department_id=created_depts["ENG"].id,
                    employee_code=f_code,
                    first_name=f_first,
                    last_name=f_last,
                    email=f_email,
                    phone="+91 9876543210",
                    date_of_joining=date(2025, 1, 1),
                    status="Active",
                )
                db.add(founder_emp)
                db.flush()
                db.add(EmployeeProfile(employee_id=founder_emp.id, address="Chennai, Tamil Nadu"))
                print(f"Created Founder account: {f_email}")

        # 7. Seed Sample Chennai & Coimbatore Employees
        sample_employees = [
            ("Kavitha", "Rajan", "kavitha.r@humeen.com", "humeen12345", "HUM-002", chennai_branch.id, "ENG", "Employee"),
            ("Senthil", "Kumar", "senthil.k@humeen.com", "humeen12345", "HUM-003", cbe_branch.id, "ENG", "Employee"),
            ("Priya", "Dharshini", "priya.d@humeen.com", "humeen12345", "HUM-004", chennai_branch.id, "HR", "HR Manager"),
            ("Priya", "Sundaram", "priya.s@humeen.com", "HR@123", "HUM-004B", chennai_branch.id, "HR", "HR Manager"),
            ("Murugan", "Subramanian", "murugan.s@humeen.com", "humeen12345", "HUM-005", cbe_branch.id, "FIN", "Finance Manager"),
        ]

        for fname, lname, email, raw_pwd, emp_code, br_id, dept_code, role_name in sample_employees:
            existing_user = db.query(User).filter(User.email == email).first()
            if not existing_user:
                u = User(
                    email=email,
                    password_hash=get_password_hash(raw_pwd or staff_password),
                    default_branch_id=br_id,
                    is_active=True,
                )
                db.add(u)
                db.flush()

                db.add(UserRole(user_id=u.id, role_id=created_roles[role_name].id, branch_id=br_id))

                existing_emp = db.query(Employee).filter(
                    (Employee.email == email) | (Employee.employee_code == emp_code)
                ).first()
                if not existing_emp:
                    emp = Employee(
                        user_id=u.id,
                        branch_id=br_id,
                        department_id=created_depts[dept_code].id,
                        employee_code=emp_code,
                        first_name=fname,
                        last_name=lname,
                        email=email,
                        phone="+91 9123456780",
                        date_of_joining=date(2025, 6, 1),
                        status="Active",
                    )
                    db.add(emp)
                    db.flush()
                    db.add(EmployeeProfile(employee_id=emp.id))
                    print(f"Seeded staff: {email} ({role_name}) in {'Chennai' if br_id == chennai_branch.id else 'Coimbatore'}")

        db.commit()
        print("\nDatabase seeding successfully completed!")
    except Exception as e:
        db.rollback()
        print(f"\nSeeding error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
