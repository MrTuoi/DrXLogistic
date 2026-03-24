from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/kt", tags=["KT Module"])


# ─── INVOICES ────────────────────────────────────────────────────────────────

@router.get("/invoices", response_model=List[schemas.InvoiceOut])
def list_invoices(db: Session = Depends(get_db)):
    return db.query(models.Invoice).order_by(models.Invoice.created_at.desc()).all()

@router.post("/invoices", response_model=schemas.InvoiceOut)
def create_invoice(data: schemas.InvoiceCreate, db: Session = Depends(get_db)):
    d = data.model_dump()
    d["total"] = d["amount"] + d.get("vat", 0)
    obj = models.Invoice(**d)
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/invoices/{id}", response_model=schemas.InvoiceOut)
def get_invoice(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Invoice).filter(models.Invoice.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy hoá đơn")
    return obj

@router.put("/invoices/{id}/pay")
def pay_invoice(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Invoice).filter(models.Invoice.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "paid"; db.commit()
    return {"message": "Hoá đơn đã được thanh toán"}

@router.put("/invoices/{id}/cancel")
def cancel_invoice(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Invoice).filter(models.Invoice.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "cancelled"; db.commit()
    return {"message": "Hoá đơn đã bị huỷ"}


# ─── DEBT RECORDS ────────────────────────────────────────────────────────────

@router.get("/debt")
def list_debt(db: Session = Depends(get_db)):
    return db.query(models.DebtRecord).order_by(models.DebtRecord.due_date.asc()).all()

@router.post("/debt")
def create_debt(customer_id: int, invoice_id: int, amount: float,
               due_date: str = None, db: Session = Depends(get_db)):
    from datetime import datetime
    obj = models.DebtRecord(
        customer_id=customer_id, invoice_id=invoice_id, amount=amount,
        due_date=datetime.strptime(due_date, "%Y-%m-%d").date() if due_date else None
    )
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/debt/summary")
def debt_summary(db: Session = Depends(get_db)):
    total = db.query(func.sum(models.DebtRecord.amount)).filter(
        models.DebtRecord.status == "outstanding"
    ).scalar() or 0
    overdue_count = db.query(func.count(models.DebtRecord.id)).filter(
        models.DebtRecord.status == "outstanding"
    ).scalar() or 0
    return {"total_outstanding": float(total), "overdue_records": overdue_count}


@router.get("/debt/aging")
def debt_aging(db: Session = Depends(get_db)):
    """Phân tích công nợ theo độ tuổi nợ (30/60/90 ngày)"""
    from datetime import date, timedelta
    today = date.today()

    records = db.query(models.DebtRecord).filter(
        models.DebtRecord.status == "outstanding"
    ).all()

    buckets = {
        "current": {"label": "Hiện tại (Chưa đến hạn)", "records": [], "total": 0.0},
        "1_30":    {"label": "1-30 ngày quá hạn",  "records": [], "total": 0.0},
        "31_60":   {"label": "31-60 ngày quá hạn", "records": [], "total": 0.0},
        "61_90":   {"label": "61-90 ngày quá hạn", "records": [], "total": 0.0},
        "90_plus": {"label": "Trên 90 ngày quá hạn","records": [], "total": 0.0},
    }

    for r in records:
        if not r.due_date:
            bucket = "current"
        else:
            days_overdue = (today - r.due_date).days
            if days_overdue <= 0:
                bucket = "current"
            elif days_overdue <= 30:
                bucket = "1_30"
            elif days_overdue <= 60:
                bucket = "31_60"
            elif days_overdue <= 90:
                bucket = "61_90"
            else:
                bucket = "90_plus"

        amount = float(r.amount or 0)
        buckets[bucket]["total"] += amount
        buckets[bucket]["records"].append({
            "id": r.id,
            "customer_id": r.customer_id,
            "invoice_id": r.invoice_id,
            "amount": amount,
            "due_date": r.due_date.isoformat() if r.due_date else None,
            "days_overdue": max(0, (today - r.due_date).days) if r.due_date else 0,
        })

    grand_total = sum(b["total"] for b in buckets.values())
    return {
        "as_of_date": today.isoformat(),
        "grand_total": grand_total,
        "buckets": [
            {"key": k, **v} for k, v in buckets.items()
        ]
    }


# ─── TRANSACTIONS ────────────────────────────────────────────────────────────

@router.get("/transactions", response_model=List[schemas.TransactionOut])
def list_transactions(db: Session = Depends(get_db)):
    return db.query(models.Transaction).order_by(models.Transaction.trans_date.desc()).all()

@router.post("/transactions", response_model=schemas.TransactionOut)
def create_transaction(data: schemas.TransactionCreate, db: Session = Depends(get_db)):
    obj = models.Transaction(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/transactions/summary")
def transaction_summary(db: Session = Depends(get_db)):
    thu = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.trans_type == "thu").scalar() or 0
    chi = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.trans_type == "chi").scalar() or 0
    return {"tong_thu": float(thu), "tong_chi": float(chi), "net": float(thu) - float(chi)}


# ─── DEPRECIATION ────────────────────────────────────────────────────────────

@router.get("/depreciation")
def list_depreciation(db: Session = Depends(get_db)):
    return db.query(models.DepreciationRecord).all()

@router.post("/depreciation")
def create_depreciation(asset_name: str, original_value: float,
                        monthly_depreciation: float, start_date: str, db: Session = Depends(get_db)):
    from datetime import datetime
    obj = models.DepreciationRecord(
        asset_name=asset_name, original_value=original_value,
        monthly_depreciation=monthly_depreciation,
        start_date=datetime.strptime(start_date, "%Y-%m-%d").date()
    )
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ─── PAYMENT REQUESTS ────────────────────────────────────────────────────────

@router.get("/payment-requests", response_model=List[schemas.PaymentRequestOut])
def list_payment_requests(db: Session = Depends(get_db)):
    return db.query(models.PaymentRequest).order_by(models.PaymentRequest.created_at.desc()).all()

@router.post("/payment-requests", response_model=schemas.PaymentRequestOut)
def create_payment_request(data: schemas.PaymentRequestCreate, db: Session = Depends(get_db)):
    obj = models.PaymentRequest(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/payment-requests/{id}/approve", response_model=schemas.PaymentRequestOut)
def approve_payment_request(id: int, user_id: int = 1, db: Session = Depends(get_db)):
    obj = db.query(models.PaymentRequest).filter(models.PaymentRequest.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy đề nghị thanh toán")
    if obj.status != "pending": raise HTTPException(400, "Trạng thái không hợp lệ")
    obj.status = "approved"
    obj.approved_by = user_id
    db.commit(); db.refresh(obj)
    return obj
