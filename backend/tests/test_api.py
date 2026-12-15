from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.main import Base, app, engine, month_after


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def employee_payload(**overrides):
    return {
        "employee_id": "PA-2001",
        "employee_name": "Riya Sen",
        "email": "riya@example.com",
        "department": "Engineering",
        "employment_status": "Active",
        **overrides,
    }


def asset_payload(**overrides):
    return {
        "asset_code": "AST-2001",
        "asset_name": "Laptop",
        "asset_category": "Laptop",
        "brand": "Lenovo",
        "model": "T14",
        "serial_number": "SN-2001",
        "purchase_date": "2026-01-01",
        "purchase_price": "1000.00",
        "warranty_expiry_date": "2027-01-01",
        **overrides,
    }


def subscription_payload(**overrides):
    return {
        "subscription_name": "Dev Suite",
        "service_provider": "Example",
        "subscription_category": "Developer Tools",
        "subscription_cost": "1200.00",
        "billing_cycle": "Yearly",
        "subscription_start_date": "2026-01-01",
        "next_renewal_date": "2027-01-01",
        "total_licenses": 10,
        "used_licenses": 4,
        "subscription_status": "Active",
        "auto_renewal": False,
        **overrides,
    }


def test_employee_uniqueness_and_active_assignment_rules(client):
    first = client.post("/employees", json=employee_payload())
    assert first.status_code == 201
    null_update = client.patch(f"/employees/{first.json()['data']['id']}", json={"department": None})
    assert null_update.status_code == 422
    duplicate = client.post("/employees", json=employee_payload(employee_id="PA-2002"))
    assert duplicate.status_code == 409

    inactive = client.post("/employees", json=employee_payload(employee_id="PA-2002", email="inactive@example.org", employment_status="Inactive"))
    assert inactive.status_code == 201
    asset = client.post("/assets", json=asset_payload())
    assert asset.status_code == 201
    assigned = client.post(f"/assets/{asset.json()['data']['id']}/assign", json={"employee_id": inactive.json()["data"]["id"]})
    assert assigned.status_code == 409


def test_asset_assignment_lifecycle_and_validation(client):
    employee = client.post("/employees", json=employee_payload()).json()["data"]
    asset = client.post("/assets", json=asset_payload()).json()["data"]
    assert asset["asset_status"] == "Available"
    invalid_status = client.patch(f"/assets/{asset['id']}", json={"asset_status": "Assigned"})
    assert invalid_status.status_code == 409
    null_update = client.patch(f"/assets/{asset['id']}", json={"notes": None})
    assert null_update.status_code == 422
    assigned = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": employee["id"]})
    assert assigned.status_code == 200
    assert assigned.json()["data"]["asset_status"] == "Assigned"
    second_assignment = client.post(f"/assets/{asset['id']}/assign", json={"employee_id": employee["id"]})
    assert second_assignment.status_code == 409
    unassigned = client.post(f"/assets/{asset['id']}/unassign")
    assert unassigned.json()["data"]["asset_status"] == "Available"
    unassigned_filter = client.get("/assets?assigned_employee_id=0").json()["data"]
    assert [item["id"] for item in unassigned_filter] == [asset["id"]]
    invalid = client.post("/assets", json=asset_payload(asset_code="BAD", serial_number="SN-BAD", warranty_expiry_date="2025-01-01"))
    assert invalid.status_code == 422


def test_subscription_renewal_and_dashboard_exclude_cancelled(client):
    active = client.post("/subscriptions", json=subscription_payload(next_renewal_date="2026-12-31")).json()["data"]
    client.post("/subscriptions", json=subscription_payload(
        subscription_name="Cancelled", next_renewal_date="2026-12-31", subscription_status="Cancelled",
    ))
    result = client.post(f"/subscriptions/{active['id']}/renew")
    assert result.status_code == 200
    assert result.json()["data"]["next_renewal_date"] == "2027-12-31"
    summary = client.get("/dashboard/summary").json()["data"]
    assert summary["active_subscriptions"] == 1
    assert Decimal(str(summary["monthly_subscription_expenses"])) == Decimal("100.00")


def test_subscription_license_validation_and_billing_equivalents(client):
    invalid = client.post("/subscriptions", json=subscription_payload(total_licenses=3, used_licenses=4))
    assert invalid.status_code == 422
    null_update = client.patch("/subscriptions/1", json={"auto_renewal": None})
    assert null_update.status_code == 422
    expected_monthly = {"Monthly": "1200.00", "Quarterly": "400.00", "Half-Yearly": "200.00", "Yearly": "100.00"}
    for cycle, monthly in expected_monthly.items():
        client.post("/subscriptions", json=subscription_payload(
            subscription_name=f"Plan {cycle}",
            billing_cycle=cycle,
            next_renewal_date="2027-01-01",
        ))
        result = client.get("/dashboard/expenses").json()["data"]
        row = next(item for item in result["license_utilization"] if item["name"] == f"Plan {cycle}")
        assert Decimal(str(row["monthly_equivalent"])) == Decimal(monthly)
        assert row["unused_licenses"] == 6
        assert row["license_utilization"] == 40


def test_calendar_month_clamps_to_last_day():
    assert month_after(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert month_after(date(2027, 11, 30), 3) == date(2028, 2, 29)


def test_upcoming_records_use_inclusive_ist_30_day_window(client):
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    client.post("/subscriptions", json=subscription_payload(
        next_renewal_date=(today + timedelta(days=30)).isoformat(),
    ))
    client.post("/subscriptions", json=subscription_payload(
        subscription_name="Cancelled plan",
        next_renewal_date=(today + timedelta(days=5)).isoformat(),
        subscription_status="Cancelled",
    ))
    asset = client.post("/assets", json=asset_payload(
        purchase_date=today.isoformat(),
        warranty_expiry_date=(today + timedelta(days=30)).isoformat(),
    )).json()["data"]
    retired = client.post("/assets", json=asset_payload(
        asset_code="AST-2002",
        serial_number="SN-2002",
        purchase_date=today.isoformat(),
        warranty_expiry_date=(today + timedelta(days=5)).isoformat(),
    )).json()["data"]
    client.patch(f"/assets/{retired['id']}", json={"asset_status": "Retired"})

    upcoming = client.get("/dashboard/upcoming-renewals").json()["data"]
    assert [item["subscription_name"] for item in upcoming["renewals"]] == ["Dev Suite"]
    assert [item["id"] for item in upcoming["warranties"]] == [asset["id"]]
