from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/op", tags=["OP Module"])


# ─── MASTER BILL ─────────────────────────────────────────────────────────────

@router.get("/master-bills", response_model=List[schemas.MasterBillOut])
def list_mbl(db: Session = Depends(get_db)):
    return db.query(models.MasterBill).order_by(models.MasterBill.created_at.desc()).all()

@router.post("/master-bills", response_model=schemas.MasterBillOut)
def create_mbl(data: schemas.MasterBillCreate, db: Session = Depends(get_db)):
    obj = models.MasterBill(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/master-bills/{id}", response_model=schemas.MasterBillOut)
def update_mbl(id: int, data: schemas.MasterBillCreate, db: Session = Depends(get_db)):
    obj = db.query(models.MasterBill).filter(models.MasterBill.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    for k, v in data.model_dump().items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj


# ─── DELIVERY ORDER ──────────────────────────────────────────────────────────

@router.get("/delivery-orders", response_model=List[schemas.DeliveryOrderOut])
def list_do(db: Session = Depends(get_db)):
    return db.query(models.DeliveryOrder).order_by(models.DeliveryOrder.created_at.desc()).all()

@router.post("/delivery-orders", response_model=schemas.DeliveryOrderOut)
def create_do(data: schemas.DeliveryOrderCreate, db: Session = Depends(get_db)):
    obj = models.DeliveryOrder(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/delivery-orders/{id}", response_model=schemas.DeliveryOrderOut)
def update_do(id: int, data: schemas.DeliveryOrderCreate, db: Session = Depends(get_db)):
    obj = db.query(models.DeliveryOrder).filter(models.DeliveryOrder.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    for k, v in data.model_dump().items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj


# ─── ARRIVAL NOTICE ──────────────────────────────────────────────────────────

@router.get("/arrival-notices", response_model=List[schemas.ArrivalNoticeOut])
def list_an(db: Session = Depends(get_db)):
    return db.query(models.ArrivalNotice).order_by(models.ArrivalNotice.created_at.desc()).all()

@router.post("/arrival-notices", response_model=schemas.ArrivalNoticeOut)
def create_an(data: schemas.ArrivalNoticeCreate, db: Session = Depends(get_db)):
    obj = models.ArrivalNotice(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/arrival-notices/{id}", response_model=schemas.ArrivalNoticeOut)
def update_an(id: int, data: schemas.ArrivalNoticeCreate, db: Session = Depends(get_db)):
    obj = db.query(models.ArrivalNotice).filter(models.ArrivalNotice.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    for k, v in data.model_dump().items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj


# ─── SOA ─────────────────────────────────────────────────────────────────────

@router.get("/soa", response_model=List[schemas.SOAOut])
def list_soa(db: Session = Depends(get_db)):
    return db.query(models.SOARecord).order_by(models.SOARecord.created_at.desc()).all()

@router.post("/soa", response_model=schemas.SOAOut)
def create_soa(data: schemas.SOACreate, db: Session = Depends(get_db)):
    obj = models.SOARecord(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/soa/{id}/approve")
def approve_soa(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.SOARecord).filter(models.SOARecord.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy SOA")
    obj.status = "approved"; db.commit()
    return {"message": "SOA đã được duyệt"}


# ─── DOCUMENTS ───────────────────────────────────────────────────────────────

from fastapi import UploadFile, File, Form
import os
import shutil

@router.get("/documents")
def list_docs(booking_id: int = None, db: Session = Depends(get_db)):
    q = db.query(models.Document)
    if booking_id:
        q = q.filter(models.Document.booking_id == booking_id)
    return q.order_by(models.Document.uploaded_at.desc()).all()

@router.post("/documents")
async def create_doc(
    booking_id: int = Form(...),
    doc_type: str = Form(...),
    doc_name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    os.makedirs("uploads", exist_ok=True)
    file_path = f"uploads/{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    file_url = f"http://localhost:8000/uploads/{file.filename}"
    obj = models.Document(booking_id=booking_id, doc_type=doc_type, doc_name=doc_name, file_url=file_url)
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ─── DAILY REPORT ────────────────────────────────────────────────────────────

@router.get("/daily-reports")
def list_daily_reports(db: Session = Depends(get_db)):
    return db.query(models.DailyReport).order_by(models.DailyReport.report_date.desc()).all()

@router.post("/daily-reports/generate")
def generate_daily_report(report_date: str, db: Session = Depends(get_db)):
    from datetime import datetime, date as dt_date
    from sqlalchemy import func
    d = datetime.strptime(report_date, "%Y-%m-%d").date()
    bookings = db.query(models.Booking).filter(
        func.date(models.Booking.created_at) == d
    ).all()
    total_containers = sum(b.container_count for b in bookings)
    existing = db.query(models.DailyReport).filter(models.DailyReport.report_date == d).first()
    if existing:
        existing.total_bookings = len(bookings)
        existing.total_containers = total_containers
        db.commit(); db.refresh(existing)
        return existing
    obj = models.DailyReport(
        report_date=d,
        total_bookings=len(bookings),
        total_containers=total_containers,
        summary=f"Báo cáo ngày {report_date}: {len(bookings)} bookings, {total_containers} containers"
    )
    db.add(obj); db.commit(); db.refresh(obj)
    return obj


# ─── BILLING ─────────────────────────────────────────────────────────────────

@router.get("/billing")
def list_billing(db: Session = Depends(get_db)):
    return db.query(models.Billing).order_by(models.Billing.created_at.desc()).all()

@router.post("/billing")
def create_billing(data: dict, db: Session = Depends(get_db)):
    obj = models.Billing(**data)
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/billing/{id}")
def get_billing(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Billing).filter(models.Billing.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    return obj

@router.put("/billing/{id}/approve")
def approve_billing(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Billing).filter(models.Billing.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "approved"; db.commit()
    return {"message": "Billing đã được duyệt"}
