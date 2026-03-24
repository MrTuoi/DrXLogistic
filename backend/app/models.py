import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text,
    Enum, ForeignKey, Date, Numeric
)
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    cs = "cs"
    op = "op"
    kt = "kt"
    sale = "sale"


class ShipmentStatus(str, enum.Enum):
    pending = "pending"
    booked = "booked"
    in_transit = "in_transit"
    arrived = "arrived"
    completed = "completed"
    cancelled = "cancelled"


class AgentTaskStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


# ─── AUTH ───────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.cs)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── MASTER DATA ─────────────────────────────────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    address = Column(Text)
    tax_code = Column(String(20))
    contact_email = Column(String(100))
    contact_phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    bookings = relationship("Booking", back_populates="customer")
    quotations = relationship("Quotation", back_populates="customer")


class Carrier(Base):
    __tablename__ = "carriers"
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    tracking_url = Column(String(500))
    contact_email = Column(String(100))


# ─── CS MODULE ───────────────────────────────────────────────────────────────

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True)
    booking_no = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    carrier_id = Column(Integer, ForeignKey("carriers.id"))
    pol = Column(String(10))      # Port of Loading
    pod = Column(String(10))      # Port of Discharge
    etd = Column(Date)            # Expected Time Departure
    eta = Column(Date)            # Expected Time Arrival
    container_type = Column(String(20))  # 20GP, 40HC...
    container_count = Column(Integer, default=1)
    commodity = Column(String(200))
    status = Column(Enum(ShipmentStatus), default=ShipmentStatus.pending)
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    customer = relationship("Customer", back_populates="bookings")
    bl_records = relationship("BLRecord", back_populates="booking")
    manifest = relationship("Manifest", back_populates="booking", uselist=False)


class BLRecord(Base):
    __tablename__ = "bl_records"
    id = Column(Integer, primary_key=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    bl_number = Column(String(50), unique=True)
    si_cutoff = Column(Date)
    shipper = Column(String(200))
    consignee = Column(String(200))
    notify_party = Column(String(200))
    description = Column(Text)
    gross_weight = Column(Numeric(12, 2))
    measurement = Column(Numeric(10, 3))
    bl_type = Column(String(20), default="OBL")  # OBL, SWB
    status = Column(String(20), default="draft")
    file_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    booking = relationship("Booking", back_populates="bl_records")


class DebitNote(Base):
    __tablename__ = "debit_notes"
    id = Column(Integer, primary_key=True)
    dn_number = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    customer_id = Column(Integer, ForeignKey("customers.id"))
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(5), default="USD")
    description = Column(Text)
    due_date = Column(Date)
    status = Column(String(20), default="unpaid")  # unpaid, paid, overdue
    created_at = Column(DateTime, default=datetime.utcnow)


class Manifest(Base):
    __tablename__ = "manifests"
    id = Column(Integer, primary_key=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), unique=True)
    vessel_name = Column(String(100))
    voyage_no = Column(String(50))
    seal_no = Column(String(100))
    container_no = Column(String(100))
    packages = Column(Integer)
    gross_weight = Column(Numeric(12, 2))
    measurement = Column(Numeric(10, 3))
    submitted_at = Column(DateTime)
    status = Column(String(20), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    booking = relationship("Booking", back_populates="manifest")


# ─── OP MODULE ───────────────────────────────────────────────────────────────

class MasterBill(Base):
    __tablename__ = "master_bills"
    id = Column(Integer, primary_key=True)
    mbl_number = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    carrier_id = Column(Integer, ForeignKey("carriers.id"))
    vessel_flight = Column(String(100))
    pol = Column(String(20))
    pod = Column(String(20))
    etd = Column(Date)
    eta = Column(Date)
    status = Column(String(20), default="draft")
    file_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

class DeliveryOrder(Base):
    __tablename__ = "delivery_orders"
    id = Column(Integer, primary_key=True)
    do_number = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    consignee = Column(String(200))
    delivery_date = Column(Date)
    valid_until = Column(Date)
    empty_return_depot = Column(String(200))
    status = Column(String(20), default="issued")
    file_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

class ArrivalNotice(Base):
    __tablename__ = "arrival_notices"
    id = Column(Integer, primary_key=True)
    an_number = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    consignee = Column(String(200))
    vessel_flight = Column(String(100))
    eta = Column(Date)
    port_of_discharge = Column(String(100))
    warehouse = Column(String(200))
    status = Column(String(20), default="draft")
    file_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

class SOARecord(Base):
    __tablename__ = "soa_records"
    id = Column(Integer, primary_key=True)
    soa_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    period_from = Column(Date)
    period_to = Column(Date)
    total_amount = Column(Numeric(15, 2))
    currency = Column(String(5), default="USD")
    status = Column(String(20), default="draft")
    file_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    doc_type = Column(String(50))  # BL, CI, PL, CO, ...
    doc_name = Column(String(200))
    file_url = Column(String(500))
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    uploaded_at = Column(DateTime, default=datetime.utcnow)


class DailyReport(Base):
    __tablename__ = "daily_reports"
    id = Column(Integer, primary_key=True)
    report_date = Column(Date, nullable=False)
    total_bookings = Column(Integer, default=0)
    total_containers = Column(Integer, default=0)
    total_revenue = Column(Numeric(15, 2), default=0)
    summary = Column(Text)
    file_url = Column(String(500))
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


class Billing(Base):
    __tablename__ = "billings"
    id = Column(Integer, primary_key=True)
    billing_no = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    customer_id = Column(Integer, ForeignKey("customers.id"))
    items = Column(Text)  # JSON string of line items (AR and AP)
    total_ar = Column(Numeric(15, 2), default=0) # Tổng thu
    total_ap = Column(Numeric(15, 2), default=0) # Tổng chi
    gross_profit = Column(Numeric(15, 2), default=0) # Lợi nhuận gộp
    currency = Column(String(5), default="VND")
    status = Column(String(20), default="draft")
    due_date = Column(Date)
    created_at = Column(DateTime, default=datetime.utcnow)

class PaymentRequest(Base):
    __tablename__ = "payment_requests"
    id = Column(Integer, primary_key=True)
    request_no = Column(String(50), unique=True, nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    vendor_name = Column(String(200))
    amount = Column(Numeric(15, 2))
    currency = Column(String(5), default="VND")
    description = Column(Text)
    status = Column(String(20), default="pending") # pending, approved, paid, rejected
    requested_by = Column(Integer, ForeignKey("users.id"))
    approved_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── KT MODULE ───────────────────────────────────────────────────────────────

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    invoice_no = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    amount = Column(Numeric(15, 2), nullable=False)
    vat = Column(Numeric(15, 2), default=0)
    total = Column(Numeric(15, 2))
    currency = Column(String(5), default="VND")
    issue_date = Column(Date)
    due_date = Column(Date)
    status = Column(String(20), default="unpaid")  # unpaid, paid, overdue, cancelled
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class DebtRecord(Base):
    __tablename__ = "debt_records"
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    amount = Column(Numeric(15, 2))
    currency = Column(String(5), default="VND")
    due_date = Column(Date)
    status = Column(String(20), default="outstanding")
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    trans_type = Column(String(10), nullable=False)  # thu / chi
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(5), default="VND")
    description = Column(Text)
    ref_number = Column(String(100))
    trans_date = Column(Date, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


class DepreciationRecord(Base):
    __tablename__ = "depreciation_records"
    id = Column(Integer, primary_key=True)
    asset_name = Column(String(200), nullable=False)
    original_value = Column(Numeric(15, 2))
    monthly_depreciation = Column(Numeric(15, 2))
    start_date = Column(Date)
    end_date = Column(Date)
    accumulated = Column(Numeric(15, 2), default=0)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── SALE MODULE ─────────────────────────────────────────────────────────────

class Quotation(Base):
    __tablename__ = "quotations"
    id = Column(Integer, primary_key=True)
    quote_no = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    pol = Column(String(10))
    pod = Column(String(10))
    container_type = Column(String(20))
    freight_rate = Column(Numeric(12, 2))
    local_charges = Column(Numeric(12, 2))
    local_charges_details = Column(Text) # JSON string of detailed Local Charges (THC, Seal, Bill, etc.)
    total_rate = Column(Numeric(12, 2))
    currency = Column(String(5), default="USD")
    valid_until = Column(Date)
    status = Column(String(20), default="draft")  # draft, sent, accepted, rejected
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="quotations")


# ─── AI AGENT ────────────────────────────────────────────────────────────────

class AgentTask(Base):
    __tablename__ = "agent_tasks"
    id = Column(Integer, primary_key=True)
    agent_type = Column(String(50), nullable=False)  # email_reader, ocr, tracking...
    status = Column(Enum(AgentTaskStatus), default=AgentTaskStatus.pending)
    input_data = Column(Text)   # JSON
    output_data = Column(Text)  # JSON
    error_message = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


class OCRResult(Base):
    __tablename__ = "ocr_results"
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("agent_tasks.id"))
    file_name = Column(String(200))
    doc_type = Column(String(50))  # invoice, bl, si
    extracted_data = Column(Text)  # JSON
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
