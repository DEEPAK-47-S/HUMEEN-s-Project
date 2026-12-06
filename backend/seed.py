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

    reset_existing_passwords = os.getenv("SEED_RESET_PASSWORDS", "").lower() == "true"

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
            "DEMO_VIEWER",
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
                code="CH",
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
            ("deepak@humeen.com", founder_password, "HUM-000", "Deepak", "Founder"),
        ]
        for f_email, f_pwd, f_code, f_first, f_last in founder_accounts:
            founder_user = db.query(User).filter(User.email == f_email).first()
            if founder_user:
                if reset_existing_passwords:
                    founder_user.password_hash = get_password_hash(f_pwd)
                    founder_user.is_active = True
            else:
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

        # 7. Seed Sample Chennai & Coimbatore Employees and Restricted Demo Viewer
        sample_employees = [
            ("Kavitha", "Rajan", "kavitha.r@humeench.com", staff_password, "CH-000002", chennai_branch.id, "ENG", "Employee"),
            ("Senthil", "Kumar", "senthil.k@humeencbe.com", staff_password, "CBE-000003", cbe_branch.id, "ENG", "Employee"),
            ("Priya", "Dharshini", "priya.d@humeench.com", staff_password, "CH-000004", chennai_branch.id, "HR", "HR Manager"),
            ("Priya", "Sundaram", "priya.s@humeench.com", staff_password, "CH-000005", chennai_branch.id, "HR", "HR Manager"),
            ("Murugan", "Subramanian", "murugan.s@humeencbe.com", staff_password, "CBE-000005", cbe_branch.id, "FIN", "Finance Manager"),
            ("Arjun", "Vel", "arjun.v@humeench.com", staff_password, "CH-000006", chennai_branch.id, "SALES", "Sales Manager"),
            ("Meera", "Krishnan", "meera.k@humeencbe.com", staff_password, "CBE-000006", cbe_branch.id, "ENG", "Project Manager"),
            ("Karthik", "Natarajan", "karthik.n@humeench.com", staff_password, "CH-000007", chennai_branch.id, "ENG", "Team Lead"),
            ("Ananya", "Client", "ananya.c@humeench.com", staff_password, "CH-000008", chennai_branch.id, "OPS", "Client"),
            ("Vikram", "SysAdmin", "vikram.sa@humeench.com", staff_password, "CH-000009", chennai_branch.id, "ENG", "Super Admin"),
            ("Ramesh", "Manager", "ramesh.m@humeencbe.com", staff_password, "CBE-000009", cbe_branch.id, "OPS", "Branch Manager"),
            ("Demo", "Viewer", "demo.viewer@humeen.com", staff_password, "HUM-DEMO-01", chennai_branch.id, "ENG", "DEMO_VIEWER"),
        ]

        for fname, lname, email, raw_pwd, emp_code, br_id, dept_code, role_name in sample_employees:
            existing_user = db.query(User).filter(User.email == email).first()
            if existing_user:
                if reset_existing_passwords:
                    existing_user.password_hash = get_password_hash(raw_pwd or staff_password)
                    existing_user.is_active = True
            else:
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

        # 8. Seed Baseline Finance, Support & Procurement records
        from app.models.finance import Invoice, InvoiceItem, Payment, CashFlowEntry
        from app.models.support import SupportTicket
        from app.models.procurement import Vendor, PurchaseRequest, PurchaseOrder, InventoryItem
        from decimal import Decimal

        founder_user = db.query(User).filter(User.email == "founder@humeen.com").first()
        f_user_id = founder_user.id if founder_user else None

        # Baseline Invoices
        if not db.query(Invoice).filter(Invoice.company_id == company.id).first():
            inv1 = Invoice(
                company_id=company.id,
                branch_id=chennai_branch.id,
                client_name="Cognizant Technology Solutions",
                invoice_number="INV-2026-0001",
                status="Paid",
                issue_date=date(2026, 1, 15),
                due_date=date(2026, 2, 15),
                currency="INR",
                subtotal=Decimal("450000.00"),
                tax_amount=Decimal("81000.00"),
                total_amount=Decimal("531000.00"),
                paid_amount=Decimal("531000.00"),
                balance_due=Decimal("0.00"),
                is_interstate=False,
                created_by=f_user_id,
            )
            db.add(inv1)
            db.flush()
            db.add(InvoiceItem(
                invoice_id=inv1.id,
                description="Enterprise Cloud Architecture & Consulting",
                quantity=Decimal("1.00"),
                unit_price=Decimal("450000.00"),
                tax_rate=Decimal("18.00"),
                cgst_rate=Decimal("9.00"),
                sgst_rate=Decimal("9.00"),
                cgst_amount=Decimal("40500.00"),
                sgst_amount=Decimal("40500.00"),
                tax_amount=Decimal("81000.00"),
                total_amount=Decimal("531000.00"),
            ))
            # Payment and Cash entry
            db.add(Payment(
                company_id=company.id,
                branch_id=chennai_branch.id,
                invoice_id=inv1.id,
                payment_number="PAY-2026-0001",
                amount=Decimal("531000.00"),
                payment_date=date(2026, 1, 20),
                payment_mode="Bank Transfer",
                reference_number="NEFT-SEED-0001",
                status="Completed",
                recorded_by=f_user_id,
            ))
            db.add(CashFlowEntry(
                company_id=company.id,
                branch_id=chennai_branch.id,
                entry_type="INFLOW",
                amount=Decimal("531000.00"),
                entry_date=date(2026, 1, 20),
                category="Customer Payment",
                description="Payment for INV-2026-0001",
                reference_id="PAY-2026-0001",
            ))

            inv2 = Invoice(
                company_id=company.id,
                branch_id=chennai_branch.id,
                client_name="Zoho Corporation",
                invoice_number="INV-2026-0002",
                status="Issued",
                issue_date=date(2026, 2, 1),
                due_date=date(2026, 3, 1),
                currency="INR",
                subtotal=Decimal("320000.00"),
                tax_amount=Decimal("57600.00"),
                total_amount=Decimal("377600.00"),
                paid_amount=Decimal("0.00"),
                balance_due=Decimal("377600.00"),
                is_interstate=False,
                created_by=f_user_id,
            )
            db.add(inv2)
            db.flush()
            db.add(InvoiceItem(
                invoice_id=inv2.id,
                description="FastAPI Backend Microservices Engineering",
                quantity=Decimal("1.00"),
                unit_price=Decimal("320000.00"),
                tax_rate=Decimal("18.00"),
                cgst_rate=Decimal("9.00"),
                sgst_rate=Decimal("9.00"),
                cgst_amount=Decimal("28800.00"),
                sgst_amount=Decimal("28800.00"),
                tax_amount=Decimal("57600.00"),
                total_amount=Decimal("377600.00"),
            ))
            print("Seeded baseline Invoices and cash flow entries")

        # Baseline Support Tickets
        if not db.query(SupportTicket).filter(SupportTicket.company_id == company.id).first():
            db.add(SupportTicket(
                company_id=company.id,
                branch_id=chennai_branch.id,
                ticket_number="SUP-2026-0001",
                title="VPN access credential reset for remote staff",
                category="IT",
                priority="MEDIUM",
                status="RESOLVED",
                contact_name="Kavitha R.",
                contact_email="kavitha.r@humeen.com",
                created_by=f_user_id,
            ))
            db.add(SupportTicket(
                company_id=company.id,
                branch_id=cbe_branch.id,
                ticket_number="SUP-2026-0002",
                title="Client portal tax invoice download error",
                category="Billing",
                priority="HIGH",
                status="OPEN",
                contact_name="Zoho Admin",
                contact_email="admin@zoho.com",
                created_by=f_user_id,
            ))
            print("Seeded baseline Support Tickets")

        # Baseline Procurement & Inventory
        if not db.query(Vendor).filter(Vendor.company_id == company.id).first():
            dell = Vendor(company_id=company.id, name="Dell Technologies India", gstin="33AABCD1234E1Z5")
            db.add(dell)
            db.flush()
            pr1 = PurchaseRequest(
                company_id=company.id,
                branch_id=chennai_branch.id,
                pr_number="PR-2026-0001",
                title="10x Developer High-Performance Workstations",
                vendor_id=dell.id,
                vendor_name=dell.name,
                estimated_budget=Decimal("850000.00"),
                status="APPROVED",
                requested_by=f_user_id,
            )
            db.add(pr1)

            # Baseline inventory items
            db.add(InventoryItem(company_id=company.id, branch_id=chennai_branch.id, item_code="DEV-LAPTOP-01", name="MacBook Pro M3 16-inch", category="Laptops & Workstations", current_stock=86, unit_cost=Decimal("180000.00")))
            db.add(InventoryItem(company_id=company.id, branch_id=chennai_branch.id, item_code="MON-4K-02", name="Dell UltraSharp 27-inch 4K", category="Monitors & Peripherals", current_stock=42, unit_cost=Decimal("35000.00")))
            db.add(InventoryItem(company_id=company.id, branch_id=cbe_branch.id, item_code="NET-SWITCH-01", name="Cisco Catalyst 24-Port Switch", category="Network Equipment", current_stock=14, unit_cost=Decimal("65000.00")))
            print("Seeded baseline Procurement & Inventory items")

        # 9. Seed 2-Year (2025-2026) Synthetic ERP Data (Invoices, Leads, Projects, Tickets, AuditLogs)
        from app.models.crm import Lead
        from app.models.projects import Project
        from app.models.identity import AuditLog
        from datetime import datetime

        if db.query(Lead).filter(Lead.company_id == company.id).count() == 0:
            sample_leads = [
                ("Zoho Corp India", "Aravind Raj", "aravind@zohocorp-demo.com", "Qualified", Decimal("650000.00"), chennai_branch.id),
                ("Freshworks Enterprise", "Divya Menon", "divya@freshworks-demo.com", "Proposal", Decimal("920000.00"), chennai_branch.id),
                ("LMW Coimbatore", "Suresh Babu", "suresh@lmw-demo.com", "Negotiation", Decimal("480000.00"), cbe_branch.id),
                ("Roots Industries", "Karthik S", "karthik@roots-demo.com", "Won", Decimal("750000.00"), cbe_branch.id),
                ("TVS Digital", "Nandini R", "nandini@tvs-demo.com", "New", Decimal("340000.00"), chennai_branch.id),
            ]
            for cname, contact, email, stage, val, br_id in sample_leads:
                db.add(Lead(
                    company_id=company.id,
                    branch_id=br_id,
                    business_name=cname,
                    contact_person=contact,
                    email=email,
                    status=stage,
                    estimated_value=val,
                    created_at=datetime(2025, 8, 15, 10, 30),
                ))

        if db.query(Project).filter(Project.company_id == company.id).count() == 0:
            sample_projects = [
                ("HUMEEN Cloud Migration", "PRJ-2025-01", "Completed", chennai_branch.id, datetime(2025, 3, 10, 9, 0)),
                ("Coimbatore IoT ERP", "PRJ-2025-02", "In Progress", cbe_branch.id, datetime(2025, 9, 5, 11, 15)),
                ("AI Copilot Rollout", "PRJ-2026-01", "Active", chennai_branch.id, datetime(2026, 2, 1, 10, 0)),
                ("FinTech GST Automation", "PRJ-2026-02", "In Progress", cbe_branch.id, datetime(2026, 6, 20, 14, 30)),
            ]
            for pname, pcode, pstatus, br_id, pcreated in sample_projects:
                db.add(Project(
                    company_id=company.id,
                    branch_id=br_id,
                    name=pname,
                    code=pcode,
                    status=pstatus,
                    created_at=pcreated,
                ))

        if db.query(Invoice).filter(Invoice.company_id == company.id).count() < 6:
            hist_invoices = [
                ("INV-2025-0001", "Zoho Corp India", "Paid", date(2025, 3, 15), Decimal("320000.00"), Decimal("320000.00"), chennai_branch.id),
                ("INV-2025-0002", "LMW Coimbatore", "Paid", date(2025, 7, 20), Decimal("410000.00"), Decimal("410000.00"), cbe_branch.id),
                ("INV-2025-0003", "Roots Industries", "Paid", date(2025, 11, 15), Decimal("280000.00"), Decimal("280000.00"), cbe_branch.id),
                ("INV-2026-0002", "Freshworks Enterprise", "Issued", date(2026, 4, 10), Decimal("540000.00"), Decimal("0.00"), chennai_branch.id),
            ]
            for inum, cname, istatus, idate, itotal, ipaid, br_id in hist_invoices:
                if not db.query(Invoice).filter(Invoice.invoice_number == inum).first():
                    db.add(Invoice(
                        company_id=company.id,
                        branch_id=br_id,
                        client_name=cname,
                        invoice_number=inum,
                        status=istatus,
                        issue_date=idate,
                        due_date=idate,
                        currency="INR",
                        subtotal=itotal,
                        tax_amount=Decimal("0.00"),
                        total_amount=itotal,
                        paid_amount=ipaid,
                        balance_due=itotal - ipaid,
                        created_by=f_user_id,
                    ))

        if db.query(AuditLog).filter(AuditLog.action == "HISTORICAL_MILESTONE").count() == 0:
            import json
            db.add(AuditLog(user_id=f_user_id, action="HISTORICAL_MILESTONE", entity_type="Company", entity_id=company.id, details=json.dumps({"note": "2025 Q1 Operations Started"}), created_at=datetime(2025, 3, 15, 10, 30)))
            db.add(AuditLog(user_id=f_user_id, action="HISTORICAL_MILESTONE", entity_type="Branch", entity_id=cbe_branch.id, details=json.dumps({"note": "Coimbatore Hub Expanded"}), created_at=datetime(2025, 11, 15, 10, 30)))
            db.add(AuditLog(user_id=f_user_id, action="HISTORICAL_MILESTONE", entity_type="Project", entity_id="PRJ-2026-01", details=json.dumps({"note": "AI Copilot Rollout"}), created_at=datetime(2026, 2, 1, 10, 0)))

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
