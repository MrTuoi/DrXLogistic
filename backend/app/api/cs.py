from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/cs", tags=["CS Module"])


# ─── CUSTOMERS ───────────────────────────────────────────────────────────────

@router.get("/customers", response_model=List[schemas.CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    return db.query(models.Customer).all()

@router.post("/customers", response_model=schemas.CustomerOut)
def create_customer(data: schemas.CustomerCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Customer).filter(models.Customer.code == data.code).first()
    if existing:
        raise HTTPException(400, "Mã khách hàng đã tồn tại")
    obj = models.Customer(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/customers/{id}", response_model=schemas.CustomerOut)
def get_customer(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Customer).filter(models.Customer.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy khách hàng")
    return obj

@router.put("/customers/{id}", response_model=schemas.CustomerOut)
def update_customer(id: int, data: schemas.CustomerCreate, db: Session = Depends(get_db)):
    obj = db.query(models.Customer).filter(models.Customer.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy khách hàng")
    for k, v in data.model_dump().items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj

@router.delete("/customers/{id}")
def delete_customer(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Customer).filter(models.Customer.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    db.delete(obj); db.commit()
    return {"message": "Đã xóa"}


# ─── BOOKINGS ────────────────────────────────────────────────────────────────

@router.get("/bookings", response_model=List[schemas.BookingOut])
def list_bookings(db: Session = Depends(get_db)):
    return db.query(models.Booking).order_by(models.Booking.created_at.desc()).all()

@router.post("/bookings", response_model=schemas.BookingOut)
def create_booking(data: schemas.BookingCreate, db: Session = Depends(get_db)):
    obj = models.Booking(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/bookings/{id}", response_model=schemas.BookingOut)
def get_booking(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Booking).filter(models.Booking.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy booking")
    return obj

@router.put("/bookings/{id}", response_model=schemas.BookingOut)
def update_booking(id: int, data: schemas.BookingCreate, db: Session = Depends(get_db)):
    obj = db.query(models.Booking).filter(models.Booking.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    for k, v in data.model_dump().items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj

@router.delete("/bookings/{id}")
def delete_booking(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.Booking).filter(models.Booking.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    db.delete(obj); db.commit()
    return {"message": "Đã xóa"}


# ─── BL / SI ─────────────────────────────────────────────────────────────────

@router.get("/bl", response_model=List[schemas.BLOut])
def list_bl(db: Session = Depends(get_db)):
    return db.query(models.BLRecord).order_by(models.BLRecord.created_at.desc()).all()

@router.post("/bl", response_model=schemas.BLOut)
def create_bl(data: schemas.BLCreate, db: Session = Depends(get_db)):
    obj = models.BLRecord(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.get("/bl/{id}", response_model=schemas.BLOut)
def get_bl(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.BLRecord).filter(models.BLRecord.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy BL")
    return obj

@router.put("/bl/{id}/status")
def update_bl_status(id: int, status: str, db: Session = Depends(get_db)):
    obj = db.query(models.BLRecord).filter(models.BLRecord.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = status; db.commit()
    return {"message": "Cập nhật thành công"}


# ─── DEBIT NOTES ─────────────────────────────────────────────────────────────

@router.get("/debit-notes", response_model=List[schemas.DebitNoteOut])
def list_dn(db: Session = Depends(get_db)):
    return db.query(models.DebitNote).order_by(models.DebitNote.created_at.desc()).all()

@router.post("/debit-notes", response_model=schemas.DebitNoteOut)
def create_dn(data: schemas.DebitNoteCreate, db: Session = Depends(get_db)):
    obj = models.DebitNote(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/debit-notes/{id}/pay")
def mark_dn_paid(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.DebitNote).filter(models.DebitNote.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "paid"; db.commit()
    return {"message": "Đã đánh dấu thanh toán"}


# ─── MANIFEST ────────────────────────────────────────────────────────────────

@router.get("/manifests", response_model=List[schemas.ManifestOut])
def list_manifests(db: Session = Depends(get_db)):
    return db.query(models.Manifest).order_by(models.Manifest.created_at.desc()).all()

@router.post("/manifests", response_model=schemas.ManifestOut)
def create_manifest(data: schemas.ManifestCreate, db: Session = Depends(get_db)):
    obj = models.Manifest(**data.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj

@router.put("/manifests/{id}/submit")
def submit_manifest(id: int, db: Session = Depends(get_db)):
    from datetime import datetime
    obj = db.query(models.Manifest).filter(models.Manifest.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy")
    obj.status = "submitted"; obj.submitted_at = datetime.utcnow(); db.commit()
    return {"message": "Manifest đã được submit"}
