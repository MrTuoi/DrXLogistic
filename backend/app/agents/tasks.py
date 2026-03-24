import json
import random
from datetime import datetime, timedelta
from app.database import SessionLocal
from app import models


def _get_db():
    db = SessionLocal()
    try:
        return db
    except:
        db.close()
        raise


def _create_task(db, agent_type: str, input_data: dict) -> models.AgentTask:
    task = models.AgentTask(
        agent_type=agent_type,
        status=models.AgentTaskStatus.running,
        input_data=json.dumps(input_data),
        started_at=datetime.utcnow()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def _finish_task(db, task: models.AgentTask, output: dict):
    task.status = models.AgentTaskStatus.completed
    task.output_data = json.dumps(output)
    task.completed_at = datetime.utcnow()
    db.commit()


def _fail_task(db, task: models.AgentTask, error: str):
    task.status = models.AgentTaskStatus.failed
    task.error_message = error
    task.completed_at = datetime.utcnow()
    db.commit()


# ─── EMAIL READER AGENT ──────────────────────────────────────────────────────

def run_email_reader_agent(params: dict = {}):
    """
    Đọc email từ IMAP, phân loại (SI, Invoice, Booking confirm),
    trích xuất file đính kèm và lưu vào database.
    """
    db = SessionLocal()
    task = _create_task(db, "email_reader", params)
    try:
        # DEMO MODE: Simulate email reading
        mock_emails = [
            {
                "from": "agent@msc.com",
                "subject": "Booking Confirmation - MSCU1234567",
                "type": "booking_confirm",
                "booking_no": f"MSCU{random.randint(1000000, 9999999)}",
                "attachments": ["booking_confirm.pdf"]
            },
            {
                "from": "customer@company.vn",
                "subject": "SI - Lô hàng tháng 3",
                "type": "si",
                "attachments": ["SI_T3_2024.xlsx"]
            },
            {
                "from": "agent@hapag-lloyd.com",
                "subject": "Invoice - HLCU9876543",
                "type": "invoice",
                "amount": random.uniform(1000, 5000),
                "currency": "USD",
                "attachments": ["invoice.pdf"]
            }
        ]
        _finish_task(db, task, {
            "emails_processed": len(mock_emails),
            "emails": mock_emails,
            "message": "DEMO MODE: Email reader mô phỏng. Cần cấu hình IMAP credentials để chạy thật."
        })
        return {"task_id": task.id, "emails_found": len(mock_emails)}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()


# ─── OCR ENGINE AGENT ────────────────────────────────────────────────────────

def run_ocr_agent(params: dict = {}):
    """
    OCR PDF/ảnh → trích xuất Invoice, BL, SI fields.
    """
    db = SessionLocal()
    task = _create_task(db, "ocr_engine", params)
    try:
        file_path = params.get("file_path", "sample.pdf")
        doc_type = params.get("doc_type", "invoice")

        # DEMO: Simulate OCR extraction
        mock_results = {
            "invoice": {
                "invoice_no": f"INV-{random.randint(10000, 99999)}",
                "amount": round(random.uniform(500, 10000), 2),
                "currency": "USD",
                "due_date": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"),
                "vendor": "MSC Mediterranean Shipping",
            },
            "bl": {
                "bl_number": f"MSCL{random.randint(100000, 999999)}",
                "shipper": "CÔNG TY TNHH XUẤT NHẬP KHẨU A",
                "consignee": "COMPANY B LTD",
                "pol": "VNSGN",
                "pod": "USLGB",
                "container": f"MSCU{random.randint(1000000, 9999999)}",
                "weight": round(random.uniform(5000, 25000), 2),
            },
            "si": {
                "shipper": "CÔNG TY TNHH A",
                "commodity": "Electronic components",
                "packages": random.randint(100, 500),
                "gross_weight": round(random.uniform(1000, 20000), 2),
            }
        }

        result = mock_results.get(doc_type, mock_results["invoice"])

        # Save OCR result
        ocr = models.OCRResult(
            task_id=task.id,
            file_name=file_path,
            doc_type=doc_type,
            extracted_data=json.dumps(result),
            confidence=round(random.uniform(0.85, 0.99), 3)
        )
        db.add(ocr); db.commit()

        _finish_task(db, task, {"extracted": result, "ocr_id": ocr.id})
        return {"task_id": task.id, "result": result}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()


# ─── TRACKING AGENT ──────────────────────────────────────────────────────────

def run_tracking_agent(params: dict = {}):
    """
    Scrape ETD/ETA từ carrier websites, auto-update shipment status.
    """
    db = SessionLocal()
    task = _create_task(db, "tracking", params)
    try:
        bookings = db.query(models.Booking).filter(
            models.Booking.status.in_(["booked", "in_transit"])
        ).all()

        updates = []
        for booking in bookings:
            # DEMO: Simulate tracking update
            statuses = ["in_transit", "arrived", "booked"]
            new_status = random.choice(statuses)
            old_status = booking.status.value if hasattr(booking.status, 'value') else str(booking.status)

            # Simulate ETD/ETA update
            if random.random() > 0.7:
                from datetime import date, timedelta
                booking.eta = date.today() + timedelta(days=random.randint(1, 14))
                db.commit()

            updates.append({
                "booking_no": booking.booking_no,
                "old_status": old_status,
                "new_status": new_status,
                "carrier": "MSC/COSCO/Hapag-Lloyd",
                "updated_at": datetime.utcnow().isoformat()
            })

        _finish_task(db, task, {
            "bookings_checked": len(bookings),
            "updates": updates,
            "message": "DEMO MODE: Cần cấu hình carrier API để scrape thật."
        })
        return {"task_id": task.id, "updated": len(updates)}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()


# ─── AUTO-FILL AGENT ─────────────────────────────────────────────────────────

def run_autofill_agent(params: dict = {}):
    """
    Tự điền dữ liệu từ OCR vào Platform.
    """
    db = SessionLocal()
    task = _create_task(db, "auto_fill", params)
    try:
        ocr_id = params.get("ocr_id")
        ocr = db.query(models.OCRResult).filter(models.OCRResult.id == ocr_id).first()

        if ocr:
            data = json.loads(ocr.extracted_data)
            filled = []
            if ocr.doc_type == "bl":
                bl = models.BLRecord(
                    bl_number=data.get("bl_number"),
                    shipper=data.get("shipper"),
                    consignee=data.get("consignee"),
                    gross_weight=data.get("weight"),
                    booking_id=params.get("booking_id"),
                )
                db.add(bl); db.commit()
                filled.append({"type": "bl_record", "id": bl.id})
            elif ocr.doc_type == "invoice":
                inv = models.Invoice(
                    invoice_no=data.get("invoice_no"),
                    amount=data.get("amount", 0),
                    currency=data.get("currency", "USD"),
                    customer_id=params.get("customer_id", 1),
                    status="unpaid"
                )
                db.add(inv); db.commit()
                filled.append({"type": "invoice", "id": inv.id})
        else:
            filled = [{"type": "demo", "message": "Không có OCR result để auto-fill"}]

        _finish_task(db, task, {"filled_records": filled})
        return {"task_id": task.id, "filled": len(filled)}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()


# ─── REMINDER AGENT ──────────────────────────────────────────────────────────

def run_reminder_agent(params: dict = {}):
    """
    Nhắc deadline SI, Manifest, thanh toán.
    """
    from datetime import date, timedelta
    db = SessionLocal()
    task = _create_task(db, "reminder", params)
    try:
        today = date.today()
        reminders = []

        # Check BL/SI cutoff deadlines
        bl_records = db.query(models.BLRecord).filter(
            models.BLRecord.si_cutoff != None,
            models.BLRecord.status != "completed"
        ).all()
        for bl in bl_records:
            days_left = (bl.si_cutoff - today).days if bl.si_cutoff else None
            if days_left is not None and 0 <= days_left <= 3:
                reminders.append({
                    "type": "SI_CUTOFF",
                    "bl_number": bl.bl_number,
                    "days_left": days_left,
                    "message": f"⚠️ BL {bl.bl_number}: SI cutoff còn {days_left} ngày!"
                })

        # Check overdue invoices
        overdue_invoices = db.query(models.Invoice).filter(
            models.Invoice.status == "unpaid",
            models.Invoice.due_date < today
        ).all()
        for inv in overdue_invoices:
            days_overdue = (today - inv.due_date).days
            reminders.append({
                "type": "OVERDUE_INVOICE",
                "invoice_no": inv.invoice_no,
                "amount": float(inv.total or inv.amount),
                "days_overdue": days_overdue,
                "message": f"🔴 Invoice {inv.invoice_no}: Quá hạn {days_overdue} ngày!"
            })

        # Check manifests due
        manifests = db.query(models.Manifest).filter(
            models.Manifest.status == "draft"
        ).all()
        for m in manifests:
            reminders.append({
                "type": "MANIFEST_PENDING",
                "booking_id": m.booking_id,
                "message": f"📋 Manifest booking #{m.booking_id} chưa submit!"
            })

        _finish_task(db, task, {"reminders": reminders, "total": len(reminders)})
        return {"task_id": task.id, "reminders": len(reminders)}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()


# ─── REPORT GEN AGENT ────────────────────────────────────────────────────────

def run_report_gen_agent(params: dict = {}):
    """
    Tạo SOA, Daily Report, Debit Note theo format.
    """
    from datetime import date
    db = SessionLocal()
    task = _create_task(db, "report_gen", params)
    try:
        report_type = params.get("report_type", "daily")
        today = date.today()

        if report_type == "daily":
            bookings = db.query(models.Booking).all()
            invoices = db.query(models.Invoice).filter(models.Invoice.status == "paid").all()
            total_revenue = sum(float(i.total or i.amount) for i in invoices)

            report = models.DailyReport(
                report_date=today,
                total_bookings=len(bookings),
                total_containers=sum(b.container_count for b in bookings),
                total_revenue=total_revenue,
                summary=f"Báo cáo {today}: {len(bookings)} bookings, doanh thu {total_revenue:,.0f} VND"
            )
            db.add(report); db.commit()
            output = {"report_id": report.id, "date": str(today), "total_bookings": len(bookings)}

        elif report_type == "soa":
            customers = db.query(models.Customer).all()
            soa_created = []
            period_from = date(today.year, today.month, 1)
            for customer in customers[:5]:  # Top 5 customers
                invoices = db.query(models.Invoice).filter(
                    models.Invoice.customer_id == customer.id,
                    models.Invoice.status != "cancelled"
                ).all()
                total = sum(float(i.total or i.amount) for i in invoices)
                if total > 0:
                    soa = models.SOARecord(
                        soa_number=f"SOA-{customer.code}-{today.strftime('%Y%m')}",
                        customer_id=customer.id,
                        period_from=period_from,
                        period_to=today,
                        total_amount=total,
                        status="draft"
                    )
                    db.add(soa); db.commit()
                    soa_created.append({"customer": customer.name, "amount": total})
            output = {"soa_generated": len(soa_created), "details": soa_created}

        else:
            output = {"message": f"Report type '{report_type}' không được hỗ trợ"}

        _finish_task(db, task, output)
        return {"task_id": task.id, "report_type": report_type}
    except Exception as e:
        _fail_task(db, task, str(e))
        raise
    finally:
        db.close()
