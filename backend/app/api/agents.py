from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models, schemas
from app.agents import tasks as agent_tasks
import json

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])

AGENT_MAP = {
    "email_reader": agent_tasks.run_email_reader_agent,
    "ocr_engine": agent_tasks.run_ocr_agent,
    "tracking": agent_tasks.run_tracking_agent,
    "auto_fill": agent_tasks.run_autofill_agent,
    "reminder": agent_tasks.run_reminder_agent,
    "report_gen": agent_tasks.run_report_gen_agent,
}


@router.post("/run")
def run_agent(data: schemas.RunAgentRequest, db: Session = Depends(get_db)):
    if data.agent_type not in AGENT_MAP:
        raise HTTPException(400, f"Agent '{data.agent_type}' không tồn tại. Chọn: {list(AGENT_MAP.keys())}")
    agent_fn = AGENT_MAP[data.agent_type]
    try:
        result = agent_fn(data.params or {})
        return {"message": f"Agent '{data.agent_type}' đã chạy thành công", "result": result}
    except Exception as e:
        raise HTTPException(500, f"Lỗi chạy agent: {str(e)}")


@router.get("/tasks", response_model=List[schemas.AgentTaskOut])
def list_tasks(agent_type: str = None, db: Session = Depends(get_db)):
    q = db.query(models.AgentTask)
    if agent_type:
        q = q.filter(models.AgentTask.agent_type == agent_type)
    return q.order_by(models.AgentTask.created_at.desc()).limit(50).all()


@router.get("/tasks/{id}", response_model=schemas.AgentTaskOut)
def get_task(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.AgentTask).filter(models.AgentTask.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy task")
    return obj


@router.get("/tasks/{id}/result")
def get_task_result(id: int, db: Session = Depends(get_db)):
    obj = db.query(models.AgentTask).filter(models.AgentTask.id == id).first()
    if not obj: raise HTTPException(404, "Không tìm thấy task")
    return {
        "task_id": obj.id,
        "agent_type": obj.agent_type,
        "status": obj.status,
        "output": json.loads(obj.output_data) if obj.output_data else None,
        "error": obj.error_message,
        "duration_seconds": (
            (obj.completed_at - obj.started_at).total_seconds()
            if obj.completed_at and obj.started_at else None
        )
    }


@router.get("/ocr-results")
def list_ocr_results(db: Session = Depends(get_db)):
    results = db.query(models.OCRResult).order_by(models.OCRResult.created_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "file_name": r.file_name,
            "doc_type": r.doc_type,
            "extracted_data": json.loads(r.extracted_data) if r.extracted_data else {},
            "confidence": r.confidence,
            "created_at": r.created_at
        }
        for r in results
    ]

from fastapi import UploadFile, File
import os
import shutil
import time

@router.post("/ocr-upload")
async def upload_for_ocr(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Save the file
    upload_dir = "uploads/ocr"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = f"{upload_dir}/{file.filename}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Simulate processing delay
    time.sleep(2)
    
    # Mock OCR data extraction based on file name or random
    doc_type = "invoice"
    if "bli" in file.filename.lower() or "bill" in file.filename.lower():
        doc_type = "bill_of_lading"
        extracted_data = {
            "shipper": "Công ty TNHH Xuất Nhập Khẩu ABC",
            "consignee": "Global Trading Co., Ltd",
            "notify_party": "Same as Consignee",
            "vessel": "MSC ALICE V.123N",
            "port_of_loading": "HO CHI MINH, SGN",
            "port_of_discharge": "LOS ANGELES, LGB",
            "container_no": "MSCU1234567",
            "seal_no": "MSC7654321",
            "description": "1000 CARTONS OF GARMENTS",
            "gross_weight": "15,000 KGS",
            "measurement": "30.5 CBM"
        }
    else:
        extracted_data = {
            "invoice_no": "INV-2024-099",
            "date": "2024-10-25",
            "vendor": "Tân Cảng Sài Gòn",
            "amount": "1,500,000",
            "currency": "VND",
            "tax": "150,000",
            "total": "1,650,000"
        }
        
    # Create DB record
    obj = models.OCRResult(
        file_name=file.filename,
        doc_type=doc_type,
        extracted_data=json.dumps(extracted_data),
        confidence=95.5
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    
    return {
        "message": "Trích xuất thành công",
        "file_url": f"http://localhost:8000/uploads/ocr/{file.filename}",
        "result": {
            "id": obj.id,
            "file_name": obj.file_name,
            "doc_type": obj.doc_type,
            "extracted_data": extracted_data,
            "confidence": obj.confidence,
            "created_at": obj.created_at
        }
    }


@router.get("/status")
def agents_status(db: Session = Depends(get_db)):
    """Dashboard status của các agents"""
    from sqlalchemy import func
    stats = db.query(
        models.AgentTask.agent_type,
        models.AgentTask.status,
        func.count(models.AgentTask.id).label("count")
    ).group_by(models.AgentTask.agent_type, models.AgentTask.status).all()

    result = {}
    for agent_type, status, count in stats:
        if agent_type not in result:
            result[agent_type] = {"completed": 0, "failed": 0, "running": 0, "pending": 0}
        result[agent_type][status] = count

    # Ensure all agents appear
    for agent in AGENT_MAP.keys():
        if agent not in result:
            result[agent] = {"completed": 0, "failed": 0, "running": 0, "pending": 0}

    return result
