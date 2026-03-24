from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
import io
import json

router = APIRouter(prefix="/api/export", tags=["Export"])


def _fmt(n):
    """Format number with commas"""
    try:
        return f"{float(n):,.0f}"
    except:
        return str(n)


# ─── EXCEL EXPORT ─────────────────────────────────────────────────────────────

@router.get("/quotation/{id}/excel")
def export_quotation_excel(id: int, db: Session = Depends(get_db)):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise HTTPException(500, "openpyxl chưa được cài. Chạy: pip install openpyxl")

    q = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not q:
        raise HTTPException(404, "Không tìm thấy Quotation")

    customer = db.query(models.Customer).filter(models.Customer.id == q.customer_id).first()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Quotation"

    # Header branding
    ws.merge_cells("A1:F1")
    ws["A1"] = "DrX LOGISTIC — FREIGHT QUOTATION"
    ws["A1"].font = Font(bold=True, size=16, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="0F172A")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    # Meta info
    thin = Side(style="thin", color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    meta = [
        ["Quote No:", q.quote_no, "Ngày hiệu lực:", str(q.valid_until or "—")],
        ["Khách hàng:", customer.name if customer else f"KH #{q.customer_id}", "Loại container:", q.container_type],
        ["Tuyến:", f"{q.pol} → {q.pod}", "Trạng thái:", q.status.upper()],
    ]
    for row_idx, row_data in enumerate(meta, start=2):
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(bold=(col_idx % 2 == 1))
            ws.row_dimensions[row_idx].height = 20

    # Charge table header
    ws.row_dimensions[6].height = 24
    headers = ["#", "Hạng mục phí", "Loại", "Đơn vị", "Số tiền", "Tiền tệ"]
    for col, h in enumerate(headers, start=1):
        cell = ws.cell(row=6, column=col, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E293B")
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    # Rows
    row = 7
    ws.cell(row=row, column=1, value=1)
    ws.cell(row=row, column=2, value="Ocean Freight")
    ws.cell(row=row, column=3, value="O/F")
    ws.cell(row=row, column=4, value="Per " + q.container_type)
    ws.cell(row=row, column=5, value=float(q.freight_rate or 0))
    ws.cell(row=row, column=6, value=q.currency)
    for c in range(1, 7):
        ws.cell(row=row, column=c).border = border
    row += 1

    local = json.loads(q.local_charges_details) if q.local_charges_details else []
    for idx, item in enumerate(local, start=2):
        ws.cell(row=row, column=1, value=idx)
        ws.cell(row=row, column=2, value=item.get("name", ""))
        ws.cell(row=row, column=3, value="Local")
        ws.cell(row=row, column=4, value="Per " + q.container_type)
        ws.cell(row=row, column=5, value=float(item.get("amount", 0)))
        ws.cell(row=row, column=6, value=q.currency)
        for c in range(1, 7):
            ws.cell(row=row, column=c).border = border
        row += 1

    # Total row
    total_cell = ws.cell(row=row, column=2, value="TOTAL RATE (ALL IN)")
    total_cell.font = Font(bold=True)
    total_cell.fill = PatternFill("solid", fgColor="F59E0B")
    total_val = ws.cell(row=row, column=5, value=float(q.total_rate or 0))
    total_val.font = Font(bold=True)
    cur_cell = ws.cell(row=row, column=6, value=q.currency)
    cur_cell.font = Font(bold=True)
    for c in range(1, 7):
        ws.cell(row=row, column=c).border = border

    # Column widths
    for col, width in enumerate([5, 30, 10, 20, 15, 10], start=1):
        ws.column_dimensions[get_column_letter(col)].width = width

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Quotation_{q.quote_no}.xlsx"}
    )


@router.get("/invoice/{id}/excel")
def export_invoice_excel(id: int, db: Session = Depends(get_db)):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise HTTPException(500, "openpyxl chưa được cài. Chạy: pip install openpyxl")

    inv = db.query(models.Invoice).filter(models.Invoice.id == id).first()
    if not inv:
        raise HTTPException(404, "Không tìm thấy Invoice")

    customer = db.query(models.Customer).filter(models.Customer.id == inv.customer_id).first()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Invoice"

    ws.merge_cells("A1:E1")
    ws["A1"] = "DrX LOGISTIC — COMMERCIAL INVOICE"
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="0F172A")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    rows = [
        ["Invoice No:", inv.invoice_no, "", "Ngày phát hành:", str(inv.issue_date or "")],
        ["Khách hàng:", customer.name if customer else f"KH #{inv.customer_id}", "", "Hạn thanh toán:", str(inv.due_date or "")],
        ["Trạng thái:", inv.status.upper()],
        [],
        ["Hạng mục", "", "Số tiền", "VAT", "Thành tiền"],
        ["Phí dịch vụ Logistics", "", _fmt(inv.amount), _fmt(inv.vat), _fmt(inv.total)],
        [],
        ["", "", "", "TỔNG CỘNG:", _fmt(inv.total) + f" {inv.currency}"],
    ]
    for r_idx, row in enumerate(rows, start=2):
        for c_idx, val in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx, value=val)

    for col, width in enumerate([20, 20, 15, 15, 20], start=1):
        ws.column_dimensions[get_column_letter(col)].width = width

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Invoice_{inv.invoice_no}.xlsx"}
    )


@router.get("/debt-aging/excel")
def export_debt_aging_excel(db: Session = Depends(get_db)):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise HTTPException(500, "openpyxl chưa được cài. Chạy: pip install openpyxl")

    from datetime import date
    today = date.today()
    records = db.query(models.DebtRecord).filter(models.DebtRecord.status == "outstanding").all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Debt Aging"

    ws.merge_cells("A1:G1")
    ws["A1"] = f"DrX LOGISTIC — DEBT AGING REPORT — As of {today}"
    ws["A1"].font = Font(bold=True, size=12, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="0F172A")
    ws["A1"].alignment = Alignment(horizontal="center")

    headers = ["ID", "Customer ID", "Invoice ID", "Amount", "Due Date", "Days Overdue", "Bucket"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=2, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E293B")

    bucket_colors = {"Hiện tại": "D1FAE5", "1-30": "FEF3C7", "31-60": "FED7AA", "61-90": "FECACA", "90+": "F87171"}

    for r_idx, rec in enumerate(records, start=3):
        if not rec.due_date:
            days_ov, bucket = 0, "Hiện tại"
        else:
            days_ov = (today - rec.due_date).days
            if days_ov <= 0:   bucket = "Hiện tại"
            elif days_ov <= 30: bucket = "1-30"
            elif days_ov <= 60: bucket = "31-60"
            elif days_ov <= 90: bucket = "61-90"
            else:               bucket = "90+"

        row_data = [rec.id, rec.customer_id, rec.invoice_id, float(rec.amount), str(rec.due_date or ""), max(0, days_ov), bucket]
        fill_color = bucket_colors.get(bucket, "FFFFFF")
        for c_idx, val in enumerate(row_data, 1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.fill = PatternFill("solid", fgColor=fill_color)

    for col, width in enumerate([8, 12, 12, 15, 15, 14, 20], 1):
        ws.column_dimensions[get_column_letter(col)].width = width

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=Debt_Aging_Report.xlsx"}
    )


# ─── PDF EXPORT ───────────────────────────────────────────────────────────────

@router.get("/quotation/{id}/pdf")
def export_quotation_pdf(id: int, db: Session = Depends(get_db)):
    try:
        from fpdf import FPDF
    except ImportError:
        raise HTTPException(500, "fpdf2 chưa được cài. Chạy: pip install fpdf2")

    q = db.query(models.Quotation).filter(models.Quotation.id == id).first()
    if not q:
        raise HTTPException(404, "Không tìm thấy Quotation")

    customer = db.query(models.Customer).filter(models.Customer.id == q.customer_id).first()

    class PDF(FPDF):
        def header(self):
            self.set_fill_color(15, 23, 42)  # Slate-900
            self.set_text_color(255, 255, 255)
            self.set_font("helvetica", "B", 16)
            self.cell(0, 15, "DrX LOGISTIC - FREIGHT QUOTATION", border=0, align="C", fill=True)
            self.ln(20)

        def footer(self):
            self.set_y(-15)
            self.set_font("helvetica", "I", 8)
            self.set_text_color(128)
            self.cell(0, 10, f"Page {self.page_no()}", align="C")

    pdf = PDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=10)

    # Info
    # Replace unicode with ascii compatible for standard helvetica
    import unicodedata
    def clean_text(text):
        if not text: return ""
        text = str(text)
        return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')

    cust_name = clean_text(customer.name if customer else f"Customer #{q.customer_id}")
    
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Quote No: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(60, 8, clean_text(q.quote_no))
    
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Valid Until: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, clean_text(q.valid_until))
    pdf.ln(8)

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Customer: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(60, 8, cust_name)
    
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Container: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, clean_text(q.container_type))
    pdf.ln(8)

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Route: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, clean_text(f"{q.pol} -> {q.pod}"))
    pdf.ln(15)

    # Table Header
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(10, 8, "#", border=1, fill=True, align="C")
    pdf.cell(70, 8, "Charge Item", border=1, fill=True, align="C")
    pdf.cell(20, 8, "Type", border=1, fill=True, align="C")
    pdf.cell(30, 8, "Unit", border=1, fill=True, align="C")
    pdf.cell(35, 8, "Amount", border=1, fill=True, align="C")
    pdf.cell(20, 8, "Curr", border=1, fill=True, align="C")
    pdf.ln()

    # Table Body
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("helvetica", "", 10)
    
    # 1. OF
    pdf.cell(10, 8, "1", border=1, align="C")
    pdf.cell(70, 8, "Ocean Freight", border=1)
    pdf.cell(20, 8, "O/F", border=1, align="C")
    pdf.cell(30, 8, clean_text(f"Per {q.container_type}"), border=1, align="C")
    pdf.cell(35, 8, _fmt(q.freight_rate), border=1, align="R")
    pdf.cell(20, 8, clean_text(q.currency), border=1, align="C")
    pdf.ln()

    # 2. Local
    row_count = 2
    local = json.loads(q.local_charges_details) if q.local_charges_details else []
    for item in local:
        pdf.cell(10, 8, str(row_count), border=1, align="C")
        pdf.cell(70, 8, clean_text(item.get("name", "")), border=1)
        pdf.cell(20, 8, "Local", border=1, align="C")
        pdf.cell(30, 8, clean_text(f"Per {q.container_type}"), border=1, align="C")
        pdf.cell(35, 8, _fmt(item.get("amount", 0)), border=1, align="R")
        pdf.cell(20, 8, clean_text(q.currency), border=1, align="C")
        pdf.ln()
        row_count += 1

    # Total
    pdf.set_font("helvetica", "B", 10)
    pdf.set_fill_color(245, 158, 11)
    pdf.cell(130, 10, "  TOTAL RATE (ALL IN)", border=1, fill=True)
    pdf.cell(35, 10, _fmt(q.total_rate), border=1, align="R")
    pdf.cell(20, 10, clean_text(q.currency), border=1, align="C")
    pdf.ln()

    pdf_bytes = pdf.output(dest="S").encode("latin-1")
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Quotation_{q.quote_no}.pdf"}
    )


@router.get("/invoice/{id}/pdf")
def export_invoice_pdf(id: int, db: Session = Depends(get_db)):
    try:
        from fpdf import FPDF
    except ImportError:
        raise HTTPException(500, "fpdf2 chưa được cài. Chạy: pip install fpdf2")

    inv = db.query(models.Invoice).filter(models.Invoice.id == id).first()
    if not inv:
        raise HTTPException(404, "Không tìm thấy Invoice")

    customer = db.query(models.Customer).filter(models.Customer.id == inv.customer_id).first()

    class PDF(FPDF):
        def header(self):
            self.set_fill_color(15, 23, 42)
            self.set_text_color(255, 255, 255)
            self.set_font("helvetica", "B", 16)
            self.cell(0, 15, "DrX LOGISTIC - COMMERCIAL INVOICE", border=0, align="C", fill=True)
            self.ln(20)

    pdf = PDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=10)

    import unicodedata
    def clean_text(text):
        if not text: return ""
        text = str(text)
        return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')

    cust_name = clean_text(customer.name if customer else f"Customer #{inv.customer_id}")

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Invoice No: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(60, 8, clean_text(inv.invoice_no))
    
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Issue Date: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, clean_text(inv.issue_date))
    pdf.ln(8)

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Customer: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(60, 8, cust_name)
    
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(30, 8, "Due Date: ")
    pdf.set_font("helvetica", "", 10)
    pdf.cell(0, 8, clean_text(inv.due_date))
    pdf.ln(15)

    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(90, 8, "Description", border=1, fill=True, align="C")
    pdf.cell(35, 8, "Amount", border=1, fill=True, align="C")
    pdf.cell(30, 8, "VAT", border=1, fill=True, align="C")
    pdf.cell(35, 8, "Total", border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("helvetica", "", 10)
    
    pdf.cell(90, 10, "Logistics Services Fee", border=1)
    pdf.cell(35, 10, _fmt(inv.amount), border=1, align="R")
    pdf.cell(30, 10, _fmt(inv.vat), border=1, align="R")
    pdf.cell(35, 10, _fmt(inv.total), border=1, align="R")
    pdf.ln()

    if inv.notes:
        pdf.cell(190, 10, f"Notes: {clean_text(inv.notes)}", border=1)
        pdf.ln()

    pdf.set_font("helvetica", "B", 12)
    pdf.cell(125, 12, "  GRAND TOTAL:", border=0, align="R")
    pdf.cell(65, 12, f"{_fmt(inv.total)} {clean_text(inv.currency)}", border=1, align="C")
    pdf.ln()

    pdf_bytes = pdf.output(dest="S").encode("latin-1")
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Invoice_{inv.invoice_no}.pdf"}
    )

