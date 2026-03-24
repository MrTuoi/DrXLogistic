from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from datetime import date

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("/")
def get_notifications(db: Session = Depends(get_db)):
    """Trả về danh sách thông báo hệ thống (hóa đơn quá hạn, yêu cầu chờ duyệt, v.v.)"""
    today = date.today()
    notifications = []

    # 1. Overdue invoices
    overdue_invoices = db.query(models.Invoice).filter(
        models.Invoice.status == "overdue"
    ).all()
    for inv in overdue_invoices:
        notifications.append({
            "id": f"inv_overdue_{inv.id}",
            "type": "danger",
            "category": "invoice",
            "title": f"Hóa đơn quá hạn: {inv.invoice_no}",
            "message": f"Hóa đơn {inv.invoice_no} đã quá hạn thanh toán — {inv.total:,.0f} {inv.currency}",
            "link": "/kt/invoices",
            "created_at": inv.due_date.isoformat() if inv.due_date else None,
        })

    # 2. Pending payment requests
    pending_prs = db.query(models.PaymentRequest).filter(
        models.PaymentRequest.status == "pending"
    ).all()
    for pr in pending_prs:
        notifications.append({
            "id": f"pr_pending_{pr.id}",
            "type": "warning",
            "category": "payment_request",
            "title": f"Đề nghị thanh toán cần duyệt: {pr.request_no}",
            "message": f"Vendor: {pr.vendor_name or 'N/A'} — {pr.amount:,.0f} {pr.currency}",
            "link": "/kt/payment-requests",
            "created_at": pr.created_at.isoformat() if pr.created_at else None,
        })

    # 3. Upcoming ETDs (ships departing within 3 days)
    from datetime import timedelta
    upcoming = db.query(models.Booking).filter(
        models.Booking.etd >= today,
        models.Booking.etd <= today + timedelta(days=3),
        models.Booking.status != models.ShipmentStatus.delivered
    ).all()
    for bk in upcoming:
        days_left = (bk.etd - today).days
        notifications.append({
            "id": f"bk_etd_{bk.id}",
            "type": "info",
            "category": "booking",
            "title": f"Lô hàng khởi hành: {bk.booking_no}",
            "message": f"ETD {'hôm nay' if days_left == 0 else f'trong {days_left} ngày'} — {bk.pol} → {bk.pod}",
            "link": "/cs/bookings",
            "created_at": today.isoformat(),
        })

    return {
        "total": len(notifications),
        "unread": len(notifications),
        "items": notifications
    }
