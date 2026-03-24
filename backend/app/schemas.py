from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr
from enum import Enum


# ─── AUTH ────────────────────────────────────────────────────────────────────

class UserRole(str, Enum):
    admin = "admin"; cs = "cs"; op = "op"; kt = "kt"; sale = "sale"

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.cs

class UserOut(BaseModel):
    id: int; full_name: str; email: str; role: UserRole; is_active: bool
    class Config: from_attributes = True

class Token(BaseModel):
    access_token: str; token_type: str; user: UserOut

class LoginRequest(BaseModel):
    email: EmailStr; password: str


# ─── CUSTOMER ────────────────────────────────────────────────────────────────

class CustomerCreate(BaseModel):
    code: str; name: str; address: Optional[str] = None
    tax_code: Optional[str] = None; contact_email: Optional[str] = None
    contact_phone: Optional[str] = None

class CustomerOut(CustomerCreate):
    id: int; created_at: datetime
    class Config: from_attributes = True


# ─── BOOKING ─────────────────────────────────────────────────────────────────

class BookingCreate(BaseModel):
    booking_no: str; customer_id: int; carrier_id: Optional[int] = None
    pol: str; pod: str; etd: Optional[date] = None; eta: Optional[date] = None
    container_type: str = "40HC"; container_count: int = 1
    commodity: Optional[str] = None; notes: Optional[str] = None

class BookingOut(BaseModel):
    id: int; booking_no: str; customer_id: int; pol: str; pod: str
    etd: Optional[date]; eta: Optional[date]; container_type: str
    container_count: int; status: str; commodity: Optional[str]
    created_at: datetime; notes: Optional[str]
    class Config: from_attributes = True


# ─── BL RECORD ───────────────────────────────────────────────────────────────

class BLCreate(BaseModel):
    booking_id: int; bl_number: Optional[str] = None; si_cutoff: Optional[date] = None
    shipper: Optional[str] = None; consignee: Optional[str] = None
    notify_party: Optional[str] = None; description: Optional[str] = None
    gross_weight: Optional[float] = None; measurement: Optional[float] = None
    bl_type: str = "OBL"

class BLOut(BLCreate):
    id: int; status: str; created_at: datetime
    class Config: from_attributes = True


# ─── DEBIT NOTE ──────────────────────────────────────────────────────────────

class DebitNoteCreate(BaseModel):
    dn_number: str; booking_id: Optional[int] = None; customer_id: int
    amount: float; currency: str = "USD"; description: Optional[str] = None
    due_date: Optional[date] = None

class DebitNoteOut(DebitNoteCreate):
    id: int; status: str; created_at: datetime
    class Config: from_attributes = True


# ─── MANIFEST ────────────────────────────────────────────────────────────────

class ManifestCreate(BaseModel):
    booking_id: int; vessel_name: Optional[str] = None; voyage_no: Optional[str] = None
    seal_no: Optional[str] = None; container_no: Optional[str] = None
    packages: Optional[int] = None; gross_weight: Optional[float] = None
    measurement: Optional[float] = None

class ManifestOut(ManifestCreate):
    id: int; status: str; created_at: datetime
    class Config: from_attributes = True


# ─── MASTER BILL ─────────────────────────────────────────────────────────────

class MasterBillCreate(BaseModel):
    mbl_number: str; booking_id: Optional[int] = None; carrier_id: Optional[int] = None
    vessel_flight: Optional[str] = None; pol: Optional[str] = None; pod: Optional[str] = None
    etd: Optional[date] = None; eta: Optional[date] = None

class MasterBillOut(MasterBillCreate):
    id: int; status: str; file_url: Optional[str]; created_at: datetime
    class Config: from_attributes = True

# ─── DELIVERY ORDER ──────────────────────────────────────────────────────────

class DeliveryOrderCreate(BaseModel):
    do_number: str; booking_id: Optional[int] = None; consignee: Optional[str] = None
    delivery_date: Optional[date] = None; valid_until: Optional[date] = None
    empty_return_depot: Optional[str] = None

class DeliveryOrderOut(DeliveryOrderCreate):
    id: int; status: str; file_url: Optional[str]; created_at: datetime
    class Config: from_attributes = True

# ─── ARRIVAL NOTICE ──────────────────────────────────────────────────────────

class ArrivalNoticeCreate(BaseModel):
    an_number: str; booking_id: Optional[int] = None; consignee: Optional[str] = None
    vessel_flight: Optional[str] = None; eta: Optional[date] = None
    port_of_discharge: Optional[str] = None; warehouse: Optional[str] = None

class ArrivalNoticeOut(ArrivalNoticeCreate):
    id: int; status: str; file_url: Optional[str]; created_at: datetime
    class Config: from_attributes = True


# ─── SOA ─────────────────────────────────────────────────────────────────────

class SOACreate(BaseModel):
    soa_number: str; customer_id: int; period_from: date; period_to: date
    total_amount: float; currency: str = "USD"

class SOAOut(SOACreate):
    id: int; status: str; created_at: datetime
    class Config: from_attributes = True


# ─── INVOICE ─────────────────────────────────────────────────────────────────

class InvoiceCreate(BaseModel):
    invoice_no: str; customer_id: int; booking_id: Optional[int] = None
    amount: float; vat: float = 0; currency: str = "VND"
    issue_date: Optional[date] = None; due_date: Optional[date] = None
    notes: Optional[str] = None

class InvoiceOut(BaseModel):
    id: int; invoice_no: str; customer_id: int; booking_id: Optional[int]
    amount: float; vat: float; total: Optional[float]; currency: str
    issue_date: Optional[date]; due_date: Optional[date]; status: str; notes: Optional[str]
    created_at: datetime
    class Config: from_attributes = True


# ─── PAYMENT REQUEST ─────────────────────────────────────────────────────────

class PaymentRequestCreate(BaseModel):
    request_no: str; booking_id: Optional[int] = None; vendor_name: Optional[str] = None
    amount: float; currency: str = "VND"; description: Optional[str] = None
    requested_by: Optional[int] = None

class PaymentRequestOut(PaymentRequestCreate):
    id: int; status: str; approved_by: Optional[int]; created_at: datetime
    class Config: from_attributes = True


# ─── TRANSACTION ─────────────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    trans_type: str; amount: float; currency: str = "VND"
    description: Optional[str] = None; ref_number: Optional[str] = None
    trans_date: date; customer_id: Optional[int] = None; invoice_id: Optional[int] = None

class TransactionOut(TransactionCreate):
    id: int; created_at: datetime
    class Config: from_attributes = True


# ─── QUOTATION ───────────────────────────────────────────────────────────────

class QuotationCreate(BaseModel):
    quote_no: str; customer_id: int; pol: str; pod: str; container_type: str = "40HC"
    freight_rate: float = 0; local_charges: float = 0; currency: str = "USD"
    local_charges_details: Optional[str] = None
    valid_until: Optional[date] = None; notes: Optional[str] = None

class QuotationOut(BaseModel):
    id: int; quote_no: str; customer_id: int; pol: str; pod: str
    container_type: str; freight_rate: float; local_charges: float
    local_charges_details: Optional[str]; total_rate: Optional[float]
    currency: str; valid_until: Optional[date]
    status: str; notes: Optional[str]; created_at: datetime
    class Config: from_attributes = True


# ─── AGENT TASK ──────────────────────────────────────────────────────────────

class AgentTaskOut(BaseModel):
    id: int; agent_type: str; status: str
    input_data: Optional[str]; output_data: Optional[str]
    error_message: Optional[str]; started_at: Optional[datetime]
    completed_at: Optional[datetime]; created_at: datetime
    class Config: from_attributes = True

class RunAgentRequest(BaseModel):
    agent_type: str
    params: Optional[dict] = {}
