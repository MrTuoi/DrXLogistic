from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/sale", tags=["Sale Module"])


# ─── QUOTATIONS ──────────────────────────────────────────────────────────────

@router.get("/quotations", response_model=List[schemas.QuotationOut])
def list_quotations(db: Session = Depends(get_db)):
    return db.query(models.Quotation).order_by(models.Quotation.created_at.desc()).all()

@router.post("/quotations", response_model=schemas.QuotationOut)
def create_quotation(data: schemas.QuotationCreate, db: Session = Depends(get_db)):
    d = data.model_dump()
    d["total_rate"] = d.get("freight_rate", 0) + d.get("local_charges", 0)
    obj = models.Quotation(**d)
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/quotations/{id}", response_model=schemas.QuotationOut)
def get_quotation(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy quotation")
    return obj

@router.put("/quotations/{id}/send")
def send_quotation(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "sent"; db.commit()
    return {"message": "Quotation đã được gửi"}

@router.put("/quotations/{id}/accept")
def accept_quotation(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "accepted"; db.commit()
    return {"message": "Quotation đã được chấp nhận"}

@router.delete("/quotations/{id}")
def delete_quotation(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    db.delete(obj); db.commit()
    return {"message": "Đã xóa"}


# ─── SALES REPORTS ───────────────────────────────────────────────────────────

@router.get("/reports/summary")
def sales_summary(db: Session = Depends(get_db)):
    total_quotes = db.query(func.count(models.Quotation.id)).scalar() or 0
    accepted = db.query(func.count(models.Quotation.id)).filter(
        models.Quotation.status == "accepted").scalar() or 0
    total_bookings = db.query(func.count(models.Booking.id)).scalar() or 0
    total_revenue = db.query(func.sum(models.Invoice.total)).filter(
        models.Invoice.status == "paid").scalar() or 0
    return {
        "total_quotations": total_quotes,
        "accepted_quotations": accepted,
        "conversion_rate": round(accepted / total_quotes * 100, 2) if total_quotes else 0,
        "total_bookings": total_bookings,
        "total_revenue_vnd": float(total_revenue)
    }

@router.get("/reports/by-customer")
def sales_by_customer(db: Session = Depends(get_db)):
    results = db.query(
        models.Customer.name,
        func.count(models.Booking.id).label("bookings"),
        func.sum(models.Invoice.total).label("revenue")
    ).join(models.Booking, models.Customer.id == models.Booking.customer_id, isouter=True)\
     .join(models.Invoice, models.Customer.id == models.Invoice.customer_id, isouter=True)\
     .group_by(models.Customer.id).all()
    return [{"customer": r[0], "bookings": r[1] or 0, "revenue": float(r[2] or 0)} for r in results]

@router.get("/reports/monthly")
def monthly_revenue(db: Session = Depends(get_db)):
    from sqlalchemy import text
    results = db.query(
        func.strftime("%Y-%m", models.Invoice.issue_date).label("month"),
        func.sum(models.Invoice.total).label("revenue"),
        func.count(models.Invoice.id).label("invoices")
    ).filter(models.Invoice.status == "paid")\
     .group_by(func.strftime("%Y-%m", models.Invoice.issue_date))\
     .order_by("month").all()
    return [{"month": r[0], "revenue": float(r[1] or 0), "invoices": r[2]} for r in results]


# ─── SALES KPI ──────────────────────────────────────────────────────────

@router.get("/reports/teu-monthly")
def teu_by_month(db: Session = Depends(get_db)):
    """Số TEU mở được theo tháng (dùng container_count trên Booking)"""
    results = db.query(
        func.strftime("%Y-%m", models.Booking.created_at).label("month"),
        func.sum(models.Booking.container_count).label("teus"),
        func.count(models.Booking.id).label("bookings")
    ).group_by(func.strftime("%Y-%m", models.Booking.created_at))\
     .order_by("month").all()
    return [{"month": r[0] or "N/A", "teus": int(r[1] or 0), "bookings": int(r[2] or 0)} for r in results]


@router.get("/reports/kpi-summary")
def kpi_summary(db: Session = Depends(get_db)):
    """Tổng hợp KPI Sale: TEU, Booking, Win Rate, Revenue"""
    total_teus = db.query(func.sum(models.Booking.container_count)).scalar() or 0
    active_bookings = db.query(func.count(models.Booking.id)).scalar() or 0
    total_quotes = db.query(func.count(models.Quotation.id)).scalar() or 0
    accepted_quotes = db.query(func.count(models.Quotation.id)).filter(
        models.Quotation.status == "accepted"
    ).scalar() or 0
    total_revenue = db.query(func.sum(models.Invoice.total)).filter(
        models.Invoice.status == "paid"
    ).scalar() or 0
    return {
        "total_teus": int(total_teus),
        "active_bookings": active_bookings,
        "total_quotations": total_quotes,
        "accepted_quotations": accepted_quotes,
        "win_rate": round(accepted_quotes / total_quotes * 100, 1) if total_quotes else 0,
        "total_revenue_paid": float(total_revenue),
    }
