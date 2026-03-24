# DrX Logistic System

Hệ thống quản lý logistics tích hợp AI — 2 tầng kiến trúc.

## Tech Stack
- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS
- **Backend**: FastAPI (Python 3.11)
- **AI Agents**: LangChain + PaddleOCR + Celery
- **Database**: PostgreSQL 15
- **Queue**: Redis + Celery

## Khởi động nhanh

```bash
# 1. Clone & vào thư mục
cd d:\DrXLogistic

# 2. Khởi động toàn bộ hệ thống
docker-compose up -d

# 3. Chạy migrations
cd backend
pip install -r requirements.txt
alembic upgrade head

# 4. Truy cập
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

## Modules
- **CS**: Booking, SI/BL, DN/AN, Manifest
- **OP**: SOA, Chứng từ, Daily Report, Billing
- **KT**: Công nợ, Hóa đơn, Thu chi, Khấu hao
- **Sale**: Quotation, Report KH, Sales Report
- **AI Agents**: Email Reader, OCR, Tracking, Auto-Fill, Reminder, Report Gen
