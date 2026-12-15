from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    create_engine,
    func,
    or_,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker


load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

IST = ZoneInfo("Asia/Kolkata")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://payassured:payassured@localhost:5432/payassured",
)
engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    from sqlalchemy.pool import StaticPool

    engine_options.update(connect_args={"check_same_thread": False}, poolclass=StaticPool)
engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint("employment_status IN ('Active', 'Inactive')", name="ck_employee_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    employee_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    department: Mapped[str] = mapped_column(String(100), index=True)
    employment_status: Mapped[str] = mapped_column(String(20), default="Active", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    assets: Mapped[list[Asset]] = relationship(back_populates="assigned_employee")


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint(
            "asset_category IN ('Laptop', 'Desktop', 'Mobile Phone', 'Monitor', "
            "'Networking Equipment', 'Accessories', 'Other')",
            name="ck_asset_category",
        ),
        CheckConstraint(
            "asset_status IN ('Available', 'Assigned', 'Under Maintenance', 'Retired')",
            name="ck_asset_status",
        ),
        CheckConstraint(
            "(asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL)",
            name="ck_asset_assignment_status",
        ),
        CheckConstraint("purchase_price > 0", name="ck_asset_purchase_price"),
        CheckConstraint("warranty_expiry_date >= purchase_date", name="ck_asset_warranty_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    asset_name: Mapped[str] = mapped_column(String(120), index=True)
    asset_category: Mapped[str] = mapped_column(String(50), index=True)
    brand: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(100))
    serial_number: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    purchase_date: Mapped[date] = mapped_column(Date)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    warranty_expiry_date: Mapped[date] = mapped_column(Date, index=True)
    asset_status: Mapped[str] = mapped_column(String(30), default="Available", index=True)
    assigned_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id", ondelete="RESTRICT"), nullable=True, index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    assigned_employee: Mapped[Employee | None] = relationship(back_populates="assets")


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint(
            "subscription_category IN ('Productivity Software', 'Cloud Infrastructure', "
            "'Artificial Intelligence', 'Developer Tools', 'Security', 'Domain and Hosting', "
            "'Communication', 'Other')",
            name="ck_subscription_category",
        ),
        CheckConstraint("billing_cycle IN ('Monthly', 'Quarterly', 'Half-Yearly', 'Yearly')", name="ck_billing_cycle"),
        CheckConstraint("subscription_status IN ('Active', 'Expired', 'Cancelled')", name="ck_subscription_status"),
        CheckConstraint("subscription_cost > 0", name="ck_subscription_cost"),
        CheckConstraint("total_licenses > 0 AND used_licenses >= 0 AND used_licenses <= total_licenses", name="ck_subscription_licenses"),
        CheckConstraint("next_renewal_date >= subscription_start_date", name="ck_subscription_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_name: Mapped[str] = mapped_column(String(120), index=True)
    service_provider: Mapped[str] = mapped_column(String(120), index=True)
    subscription_category: Mapped[str] = mapped_column(String(60), index=True)
    subscription_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    billing_cycle: Mapped[str] = mapped_column(String(20), index=True)
    subscription_start_date: Mapped[date] = mapped_column(Date)
    next_renewal_date: Mapped[date] = mapped_column(Date, index=True)
    total_licenses: Mapped[int] = mapped_column(Integer)
    used_licenses: Mapped[int] = mapped_column(Integer)
    subscription_status: Mapped[str] = mapped_column(String(20), default="Active", index=True)
    auto_renewal: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


EmployeeStatus = Literal["Active", "Inactive"]
AssetCategory = Literal["Laptop", "Desktop", "Mobile Phone", "Monitor", "Networking Equipment", "Accessories", "Other"]
AssetStatus = Literal["Available", "Assigned", "Under Maintenance", "Retired"]
SubscriptionCategory = Literal[
    "Productivity Software", "Cloud Infrastructure", "Artificial Intelligence", "Developer Tools",
    "Security", "Domain and Hosting", "Communication", "Other",
]
BillingCycle = Literal["Monthly", "Quarterly", "Half-Yearly", "Yearly"]
SubscriptionStatus = Literal["Active", "Expired", "Cancelled"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=40)
    employee_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    department: str = Field(min_length=1, max_length=100)
    employment_status: EmployeeStatus = "Active"


class EmployeePatch(BaseModel):
    employee_id: str | None = Field(default=None, min_length=1, max_length=40)
    employee_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    department: str | None = Field(default=None, min_length=1, max_length=100)
    employment_status: EmployeeStatus | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_updates(cls, value):
        if isinstance(value, dict) and any(item is None for item in value.values()):
            raise ValueError("Employee fields cannot be null.")
        return value


class EmployeeOut(ORMModel):
    id: int
    employee_id: str
    employee_name: str
    email: str
    department: str
    employment_status: str


class AssetCreate(BaseModel):
    asset_code: str = Field(min_length=1, max_length=40)
    asset_name: str = Field(min_length=1, max_length=120)
    asset_category: AssetCategory
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=100)
    serial_number: str = Field(min_length=1, max_length=100)
    purchase_date: date
    purchase_price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    warranty_expiry_date: date
    notes: str = ""

    @model_validator(mode="after")
    def warranty_after_purchase(self):
        if self.warranty_expiry_date < self.purchase_date:
            raise ValueError("Warranty expiry cannot be earlier than purchase date.")
        return self


class AssetPatch(BaseModel):
    asset_name: str | None = Field(default=None, min_length=1, max_length=120)
    asset_category: AssetCategory | None = None
    brand: str | None = Field(default=None, min_length=1, max_length=80)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    serial_number: str | None = Field(default=None, min_length=1, max_length=100)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    warranty_expiry_date: date | None = None
    asset_status: AssetStatus | None = None
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_updates(cls, value):
        if isinstance(value, dict) and any(item is None for item in value.values()):
            raise ValueError("Asset fields cannot be null.")
        return value


class AssetOut(ORMModel):
    id: int
    asset_code: str
    asset_name: str
    asset_category: str
    brand: str
    model: str
    serial_number: str
    purchase_date: date
    purchase_price: Decimal
    warranty_expiry_date: date
    asset_status: str
    assigned_employee_id: int | None
    notes: str
    assigned_employee: EmployeeOut | None = None


class AssignAsset(BaseModel):
    employee_id: int


class SubscriptionCreate(BaseModel):
    subscription_name: str = Field(min_length=1, max_length=120)
    service_provider: str = Field(min_length=1, max_length=120)
    subscription_category: SubscriptionCategory
    subscription_cost: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: int = Field(gt=0)
    used_licenses: int = Field(ge=0)
    subscription_status: SubscriptionStatus = "Active"
    auto_renewal: bool = False
    notes: str = ""

    @model_validator(mode="after")
    def validate_subscription(self):
        if self.used_licenses > self.total_licenses:
            raise ValueError("Used licenses cannot exceed purchased licenses.")
        if self.next_renewal_date < self.subscription_start_date:
            raise ValueError("Next renewal date cannot be earlier than the start date.")
        return self


class SubscriptionPatch(BaseModel):
    subscription_name: str | None = Field(default=None, min_length=1, max_length=120)
    service_provider: str | None = Field(default=None, min_length=1, max_length=120)
    subscription_category: SubscriptionCategory | None = None
    subscription_cost: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    billing_cycle: BillingCycle | None = None
    subscription_start_date: date | None = None
    next_renewal_date: date | None = None
    total_licenses: int | None = Field(default=None, gt=0)
    used_licenses: int | None = Field(default=None, ge=0)
    subscription_status: SubscriptionStatus | None = None
    auto_renewal: bool | None = None
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_updates(cls, value):
        if isinstance(value, dict) and any(item is None for item in value.values()):
            raise ValueError("Subscription fields cannot be null.")
        return value


class SubscriptionOut(ORMModel):
    id: int
    subscription_name: str
    service_provider: str
    subscription_category: str
    subscription_cost: Decimal
    billing_cycle: str
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: int
    used_licenses: int
    subscription_status: str
    auto_renewal: bool
    notes: str


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def not_found(resource: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{resource} not found.")


def commit_or_conflict(db: Session, message: str = "A record with one of these unique values already exists.") -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=message) from exc


def get_asset(db: Session, asset_id: int, for_update: bool = False) -> Asset:
    if for_update:
        record = db.scalar(select(Asset).where(Asset.id == asset_id).with_for_update())
    else:
        record = db.get(Asset, asset_id)
    if record is None:
        raise not_found("Asset")
    return record


def get_subscription(db: Session, subscription_id: int, for_update: bool = False) -> Subscription:
    if for_update:
        record = db.scalar(select(Subscription).where(Subscription.id == subscription_id).with_for_update())
    else:
        record = db.get(Subscription, subscription_id)
    if record is None:
        raise not_found("Subscription")
    return record


def month_after(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    next_month = date(year + (month == 12), month % 12 + 1, 1)
    last_day = (next_month - timedelta(days=1)).day
    return date(year, month, min(value.day, last_day))


def billing_months(cycle: str) -> int:
    return {"Monthly": 1, "Quarterly": 3, "Half-Yearly": 6, "Yearly": 12}[cycle]


def monthly_cost(subscription: Subscription) -> Decimal:
    return subscription.subscription_cost / Decimal(billing_months(subscription.billing_cycle))


def annual_cost(subscription: Subscription) -> Decimal:
    return monthly_cost(subscription) * Decimal(12)


def subscription_metrics(subscription: Subscription) -> dict:
    unused = subscription.total_licenses - subscription.used_licenses
    utilization = Decimal(subscription.used_licenses) / Decimal(subscription.total_licenses) * Decimal(100)
    monthly = monthly_cost(subscription)
    return {
        "id": subscription.id,
        "name": subscription.subscription_name,
        "service_provider": subscription.service_provider,
        "category": subscription.subscription_category,
        "monthly_equivalent": monthly.quantize(Decimal("0.01")),
        "annual_equivalent": annual_cost(subscription).quantize(Decimal("0.01")),
        "total_licenses": subscription.total_licenses,
        "used_licenses": subscription.used_licenses,
        "unused_licenses": unused,
        "license_utilization": utilization.quantize(Decimal("0.01")),
        "unused_license_monthly_cost": (monthly * Decimal(unused) / Decimal(subscription.total_licenses)).quantize(Decimal("0.01")),
        "low_utilization": utilization < Decimal(50),
        "next_renewal_date": subscription.next_renewal_date,
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="PayAssured Technology Hub API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(db: DbSession):
    db.execute(select(1))
    return {"data": {"status": "ok"}}


@app.post("/employees", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, db: DbSession):
    employee = Employee(**payload.model_dump())
    db.add(employee)
    commit_or_conflict(db, "Employee ID or email already exists.")
    db.refresh(employee)
    return {"data": EmployeeOut.model_validate(employee)}


@app.get("/employees")
def list_employees(
    db: DbSession,
    department: str | None = None,
    status_filter: Annotated[EmployeeStatus | None, Query(alias="status")] = None,
    search: str | None = None,
):
    query = select(Employee)
    if department:
        query = query.where(Employee.department == department)
    if status_filter:
        query = query.where(Employee.employment_status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Employee.employee_name.ilike(term), Employee.employee_id.ilike(term), Employee.email.ilike(term)))
    records = db.scalars(query.order_by(Employee.employee_name)).all()
    return {"data": [EmployeeOut.model_validate(record) for record in records]}


@app.get("/employees/{employee_id}")
def read_employee(employee_id: int, db: DbSession):
    record = db.get(Employee, employee_id)
    if record is None:
        raise not_found("Employee")
    return {"data": EmployeeOut.model_validate(record)}


@app.patch("/employees/{employee_id}")
def update_employee(employee_id: int, payload: EmployeePatch, db: DbSession):
    record = db.scalar(select(Employee).where(Employee.id == employee_id).with_for_update())
    if record is None:
        raise not_found("Employee")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(record, key, value)
    commit_or_conflict(db, "Employee ID or email already exists.")
    db.refresh(record)
    return {"data": EmployeeOut.model_validate(record)}


@app.post("/assets", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_asset(payload: AssetCreate, db: DbSession):
    record = Asset(**payload.model_dump(), asset_status="Available")
    db.add(record)
    commit_or_conflict(db, "Asset ID or serial number already exists.")
    db.refresh(record)
    return {"data": AssetOut.model_validate(record)}


@app.get("/assets")
def list_assets(
    db: DbSession,
    category: AssetCategory | None = None,
    status_filter: Annotated[AssetStatus | None, Query(alias="status")] = None,
    assigned_employee_id: int | None = None,
    search: str | None = None,
    sort_by: Literal["purchase_price", "purchase_date", "asset_name"] = "purchase_date",
    sort_order: Literal["asc", "desc"] = "desc",
):
    query = select(Asset)
    if category:
        query = query.where(Asset.asset_category == category)
    if status_filter:
        query = query.where(Asset.asset_status == status_filter)
    if assigned_employee_id == 0:
        query = query.where(Asset.assigned_employee_id.is_(None))
    elif assigned_employee_id is not None:
        query = query.where(Asset.assigned_employee_id == assigned_employee_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Asset.asset_name.ilike(term), Asset.asset_code.ilike(term), Asset.serial_number.ilike(term)))
    column = {"purchase_price": Asset.purchase_price, "purchase_date": Asset.purchase_date, "asset_name": Asset.asset_name}[sort_by]
    query = query.order_by(column.desc() if sort_order == "desc" else column.asc())
    records = db.scalars(query).all()
    return {"data": [AssetOut.model_validate(record) for record in records]}


@app.get("/assets/{asset_id}")
def read_asset(asset_id: int, db: DbSession):
    return {"data": AssetOut.model_validate(get_asset(db, asset_id))}


@app.patch("/assets/{asset_id}")
def update_asset(asset_id: int, payload: AssetPatch, db: DbSession):
    record = get_asset(db, asset_id, for_update=True)
    updates = payload.model_dump(exclude_unset=True)
    next_purchase = updates.get("purchase_date", record.purchase_date)
    next_warranty = updates.get("warranty_expiry_date", record.warranty_expiry_date)
    if next_warranty < next_purchase:
        raise HTTPException(status_code=422, detail="Warranty expiry cannot be earlier than purchase date.")
    next_status = updates.get("asset_status", record.asset_status)
    if next_status == "Assigned" and record.assigned_employee_id is None:
        raise HTTPException(status_code=409, detail="Assign this asset to an employee to mark it as assigned.")
    if record.assigned_employee_id is not None and next_status != "Assigned":
        raise HTTPException(status_code=409, detail="Unassign this asset before changing its status.")
    for key, value in updates.items():
        if value is not None:
            setattr(record, key, value)
    commit_or_conflict(db, "Serial number already exists.")
    db.refresh(record)
    return {"data": AssetOut.model_validate(record)}


@app.post("/assets/{asset_id}/assign")
def assign_asset(asset_id: int, payload: AssignAsset, db: DbSession):
    record = get_asset(db, asset_id, for_update=True)
    employee = db.scalar(select(Employee).where(Employee.id == payload.employee_id).with_for_update())
    if employee is None:
        raise not_found("Employee")
    if employee.employment_status != "Active":
        raise HTTPException(status_code=409, detail="Only active employees can receive asset assignments.")
    if record.asset_status != "Available" or record.assigned_employee_id is not None:
        raise HTTPException(status_code=409, detail="Only available, unassigned assets can be assigned.")
    record.assigned_employee_id = employee.id
    record.asset_status = "Assigned"
    db.commit()
    db.refresh(record)
    return {"data": AssetOut.model_validate(record)}


@app.post("/assets/{asset_id}/unassign")
def unassign_asset(asset_id: int, db: DbSession):
    record = get_asset(db, asset_id, for_update=True)
    if record.assigned_employee_id is None:
        raise HTTPException(status_code=409, detail="This asset is not assigned.")
    record.assigned_employee_id = None
    record.asset_status = "Available"
    db.commit()
    db.refresh(record)
    return {"data": AssetOut.model_validate(record)}


@app.post("/subscriptions", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_subscription(payload: SubscriptionCreate, db: DbSession):
    record = Subscription(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"data": SubscriptionOut.model_validate(record)}


@app.get("/subscriptions")
def list_subscriptions(
    db: DbSession,
    status_filter: Annotated[SubscriptionStatus | None, Query(alias="status")] = None,
    category: SubscriptionCategory | None = None,
    billing_cycle: BillingCycle | None = None,
    search: str | None = None,
):
    query = select(Subscription)
    if status_filter:
        query = query.where(Subscription.subscription_status == status_filter)
    if category:
        query = query.where(Subscription.subscription_category == category)
    if billing_cycle:
        query = query.where(Subscription.billing_cycle == billing_cycle)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Subscription.subscription_name.ilike(term), Subscription.service_provider.ilike(term)))
    records = db.scalars(query.order_by(Subscription.next_renewal_date)).all()
    return {"data": [SubscriptionOut.model_validate(record) for record in records]}


@app.get("/subscriptions/{subscription_id}")
def read_subscription(subscription_id: int, db: DbSession):
    return {"data": SubscriptionOut.model_validate(get_subscription(db, subscription_id))}


@app.patch("/subscriptions/{subscription_id}")
def update_subscription(subscription_id: int, payload: SubscriptionPatch, db: DbSession):
    record = get_subscription(db, subscription_id, for_update=True)
    updates = payload.model_dump(exclude_unset=True)
    total = updates.get("total_licenses", record.total_licenses)
    used = updates.get("used_licenses", record.used_licenses)
    start = updates.get("subscription_start_date", record.subscription_start_date)
    renewal = updates.get("next_renewal_date", record.next_renewal_date)
    if used > total:
        raise HTTPException(status_code=422, detail="Used licenses cannot exceed purchased licenses.")
    if renewal < start:
        raise HTTPException(status_code=422, detail="Next renewal date cannot be earlier than the start date.")
    for key, value in updates.items():
        if value is not None:
            setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return {"data": SubscriptionOut.model_validate(record)}


@app.post("/subscriptions/{subscription_id}/renew")
def renew_subscription(subscription_id: int, db: DbSession):
    record = get_subscription(db, subscription_id, for_update=True)
    if record.subscription_status != "Active":
        raise HTTPException(status_code=409, detail="Only active subscriptions can be renewed.")
    record.next_renewal_date = month_after(record.next_renewal_date, billing_months(record.billing_cycle))
    db.commit()
    db.refresh(record)
    return {"data": SubscriptionOut.model_validate(record)}


def upcoming_records(db: Session, today: date) -> tuple[list[Subscription], list[Asset]]:
    until = today + timedelta(days=30)
    renewals = db.scalars(
        select(Subscription)
        .where(
            Subscription.subscription_status == "Active",
            Subscription.next_renewal_date >= today,
            Subscription.next_renewal_date <= until,
        )
        .order_by(Subscription.next_renewal_date)
    ).all()
    warranties = db.scalars(
        select(Asset)
        .where(
            Asset.asset_status != "Retired",
            Asset.warranty_expiry_date >= today,
            Asset.warranty_expiry_date <= until,
        )
        .order_by(Asset.warranty_expiry_date)
    ).all()
    return renewals, warranties


@app.get("/dashboard/summary")
def dashboard_summary(db: DbSession):
    today = datetime.now(IST).date()
    assets = db.scalars(select(Asset)).all()
    active_subscriptions = db.scalars(
        select(Subscription).where(Subscription.subscription_status == "Active")
    ).all()
    renewals, warranties = upcoming_records(db, today)
    monthly = sum((monthly_cost(item) for item in active_subscriptions), Decimal("0"))
    annual = sum((annual_cost(item) for item in active_subscriptions), Decimal("0"))
    unused = sum(item.total_licenses - item.used_licenses for item in active_subscriptions)
    unused_cost = sum(
        (monthly_cost(item) * Decimal(item.total_licenses - item.used_licenses) / Decimal(item.total_licenses)
         for item in active_subscriptions),
        Decimal("0"),
    )
    return {
        "data": {
            "total_assets": len(assets),
            "assigned_assets": sum(item.asset_status == "Assigned" for item in assets),
            "available_assets": sum(item.asset_status == "Available" for item in assets),
            "assets_under_maintenance": sum(item.asset_status == "Under Maintenance" for item in assets),
            "asset_purchase_value": sum((item.purchase_price for item in assets), Decimal("0")).quantize(Decimal("0.01")),
            "active_subscriptions": len(active_subscriptions),
            "monthly_subscription_expenses": monthly.quantize(Decimal("0.01")),
            "annual_subscription_expenses": annual.quantize(Decimal("0.01")),
            "renewals_within_30_days": len(renewals),
            "warranties_within_30_days": len(warranties),
            "unused_licenses": unused,
            "unused_license_monthly_cost": unused_cost.quantize(Decimal("0.01")),
            "as_of_date": today,
        }
    }


@app.get("/dashboard/expenses")
def dashboard_expenses(db: DbSession):
    records = db.scalars(select(Subscription).where(Subscription.subscription_status == "Active")).all()
    categories: dict[str, Decimal] = {}
    providers: dict[str, Decimal] = {}
    utilization = []
    for record in records:
        monthly = monthly_cost(record)
        categories[record.subscription_category] = categories.get(record.subscription_category, Decimal("0")) + monthly
        providers[record.service_provider] = providers.get(record.service_provider, Decimal("0")) + monthly
        utilization.append(subscription_metrics(record))
    return {
        "data": {
            "by_category": [{"category": key, "monthly_cost": value.quantize(Decimal("0.01"))} for key, value in sorted(categories.items())],
            "by_provider": [{"service_provider": key, "monthly_cost": value.quantize(Decimal("0.01"))} for key, value in sorted(providers.items())],
            "license_utilization": utilization,
        }
    }


@app.get("/dashboard/upcoming-renewals")
def dashboard_upcoming(db: DbSession):
    today = datetime.now(IST).date()
    renewals, warranties = upcoming_records(db, today)
    return {
        "data": {
            "renewals": [SubscriptionOut.model_validate(item) for item in renewals],
            "warranties": [AssetOut.model_validate(item) for item in warranties],
        }
    }
