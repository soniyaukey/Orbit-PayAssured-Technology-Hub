from datetime import datetime, timedelta
from decimal import Decimal

from app.main import Asset, Base, Employee, SessionLocal, Subscription, engine, IST


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(Employee).first():
            print("Sample data already exists; no changes made.")
            return

        employees = [
            Employee(employee_id="PA-1001", employee_name="Aarav Mehta", email="aarav.mehta@example.test", department="Engineering", employment_status="Active"),
            Employee(employee_id="PA-1002", employee_name="Diya Shah", email="diya.shah@example.test", department="Design", employment_status="Active"),
            Employee(employee_id="PA-1003", employee_name="Kabir Rao", email="kabir.rao@example.test", department="Finance", employment_status="Active"),
            Employee(employee_id="PA-1004", employee_name="Mira Iyer", email="mira.iyer@example.test", department="Operations", employment_status="Active"),
            Employee(employee_id="PA-1005", employee_name="Ishaan Das", email="ishaan.das@example.test", department="Engineering", employment_status="Inactive"),
        ]
        db.add_all(employees)
        db.flush()
        today = datetime.now(IST).date()
        asset_rows = [
            ("AST-1001", "ThinkPad X1 Carbon", "Laptop", "Lenovo", "X1 Carbon Gen 11", "SN-PA-7001", 125000, "Assigned", employees[0], 14),
            ("AST-1002", "MacBook Air", "Laptop", "Apple", "M3 13-inch", "SN-PA-7002", 118000, "Assigned", employees[1], 120),
            ("AST-1003", "Latitude 5440", "Laptop", "Dell", "5440", "SN-PA-7003", 87000, "Available", None, 250),
            ("AST-1004", "ThinkCentre M90", "Desktop", "Lenovo", "M90q Gen 4", "SN-PA-7004", 99000, "Available", None, 90),
            ("AST-1005", "Pixel 9", "Mobile Phone", "Google", "Pixel 9", "SN-PA-7005", 82000, "Assigned", employees[2], 180),
            ("AST-1006", "UltraSharp 27", "Monitor", "Dell", "U2723QE", "SN-PA-7006", 54000, "Available", None, 12),
            ("AST-1007", "Wi-Fi 6 Router", "Networking Equipment", "Ubiquiti", "U6 Pro", "SN-PA-7007", 26000, "Under Maintenance", None, 60),
            ("AST-1008", "USB-C Dock", "Accessories", "Anker", "777 Dock", "SN-PA-7008", 18000, "Available", None, 365),
            ("AST-1009", "iPhone 14", "Mobile Phone", "Apple", "iPhone 14", "SN-PA-7009", 76000, "Retired", None, -30),
            ("AST-1010", "Surface Laptop 6", "Laptop", "Microsoft", "Surface Laptop 6", "SN-PA-7010", 145000, "Assigned", employees[3], 300),
        ]
        for code, name, category, brand, model, serial, price, state, employee, warranty_days in asset_rows:
            purchase = today - timedelta(days=365)
            db.add(Asset(
                asset_code=code, asset_name=name, asset_category=category, brand=brand, model=model,
                serial_number=serial, purchase_date=purchase, purchase_price=Decimal(price),
                warranty_expiry_date=max(purchase, today + timedelta(days=warranty_days)),
                asset_status=state, assigned_employee=employee, notes="Fictional sample inventory record.",
            ))

        subscription_rows = [
            ("Workspace Business", "Google", "Productivity Software", 10000, "Monthly", 25, 18, 7, True, 7),
            ("GitHub Team", "GitHub", "Developer Tools", 24000, "Yearly", 20, 12, 12, True, 18),
            ("Cloud Platform", "CloudNova", "Cloud Infrastructure", 30000, "Quarterly", 10, 9, 3, False, 4),
            ("AI API Credits", "ModelWorks", "Artificial Intelligence", 18000, "Monthly", 15, 5, 1, False, 21),
            ("Secure Endpoint", "SafeLayer", "Security", 36000, "Half-Yearly", 30, 28, 8, True, 45),
            ("Project Flow", "FlowBoard", "Communication", 12000, "Yearly", 12, 4, 10, False, 70),
            ("Team CRM", "Northstar CRM", "Other", 15000, "Quarterly", 8, 6, 40, True, 95),
            ("Company Domains", "DomainLane", "Domain and Hosting", 6000, "Yearly", 5, 2, 20, False, 14),
        ]
        for name, provider, category, cost, cycle, total, used, days, auto, renewal_days in subscription_rows:
            db.add(Subscription(
                subscription_name=name, service_provider=provider, subscription_category=category,
                subscription_cost=Decimal(cost), billing_cycle=cycle,
                subscription_start_date=today - timedelta(days=180),
                next_renewal_date=today + timedelta(days=renewal_days),
                total_licenses=total, used_licenses=used,
                subscription_status="Cancelled" if name == "Project Flow" else "Active",
                auto_renewal=auto, notes="Illustrative fictional subscription.",
            ))
        db.commit()
        print("Inserted 5 employees, 10 assets, and 8 subscriptions.")


if __name__ == "__main__":
    seed()
