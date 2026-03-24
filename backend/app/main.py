from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine
from app import models
from app.api import auth, cs, op, kt, sale, agents, notifications
from app.api import export as export_router

# Create all tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Hệ thống quản lý Logistics tích hợp AI — DrX Logistic",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
import os
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Register routers
app.include_router(auth.router)
app.include_router(cs.router)
app.include_router(op.router)
app.include_router(kt.router)
app.include_router(sale.router)
app.include_router(agents.router)
app.include_router(export_router.router)
app.include_router(notifications.router)


@app.get("/", tags=["Root"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


@app.on_event("startup")
async def startup_event():
    """Seed initial data on first run"""
    from app.database import SessionLocal
    from app.auth import hash_password
    db = SessionLocal()
    try:
        # Create admin user if not exists
        admin = db.query(models.User).filter(models.User.email == "admin@drxlogistic.vn").first()
        if not admin:
            admin_user = models.User(
                full_name="Administrator",
                email="admin@drxlogistic.vn",
                hashed_password=hash_password("Admin@123"),
                role=models.UserRole.admin
            )
            db.add(admin_user)

            # Demo users for each role
            demo_users = [
                models.User(full_name="CS Officer", email="cs@drxlogistic.vn",
                           hashed_password=hash_password("Demo@123"), role=models.UserRole.cs),
                models.User(full_name="OP Manager", email="op@drxlogistic.vn",
                           hashed_password=hash_password("Demo@123"), role=models.UserRole.op),
                models.User(full_name="KT Accountant", email="kt@drxlogistic.vn",
                           hashed_password=hash_password("Demo@123"), role=models.UserRole.kt),
                models.User(full_name="Sale Executive", email="sale@drxlogistic.vn",
                           hashed_password=hash_password("Demo@123"), role=models.UserRole.sale),
            ]
            for u in demo_users:
                db.add(u)

            # Sample customers
            customers = [
                models.Customer(code="KH001", name="Công ty TNHH Xuất Nhập Khẩu Minh Châu",
                               tax_code="0301234567", contact_email="info@minhchau.vn",
                               contact_phone="0901234567", address="123 Nguyễn Thị Minh Khai, Q1, TP.HCM"),
                models.Customer(code="KH002", name="Thương Mại Á Châu Co., Ltd",
                               tax_code="0309876543", contact_email="export@achau.com",
                               contact_phone="0987654321", address="456 Lý Thường Kiệt, Q10, TP.HCM"),
                models.Customer(code="KH003", name="Pacific Trading & Logistics JSC",
                               tax_code="0312345678", contact_email="ops@pacificvn.com",
                               contact_phone="0933445566", address="Hà Nội"),
                models.Customer(code="KH004", name="Kim Long Export Import Co.",
                               tax_code="0315678901", contact_email="hello@kimlong.vn",
                               contact_phone="0911223344"), 
            ]
            for c in customers:
                db.add(c)

            # Sample carriers
            carriers = [
                models.Carrier(code="MSC", name="MSC Mediterranean Shipping",
                              tracking_url="https://www.msc.com/track-a-shipment"),
                models.Carrier(code="HAPAG", name="Hapag-Lloyd",
                              tracking_url="https://www.hapag-lloyd.com/en/online-business/track/track-by-booking-solution.html"),
                models.Carrier(code="COSCO", name="COSCO Shipping Lines",
                              tracking_url="https://en.coscoshipping.com/col-service/tracking"),
                models.Carrier(code="EVERGREEN", name="Evergreen Marine Corp",
                              tracking_url="https://www.shipmentlink.com/servlet/TDB1_CargoTracking.do"),
            ]
            for c in carriers:
                db.add(c)

            db.commit()

            # Sample bookings
            import random
            from datetime import date, timedelta
            pols = ["VNSGN", "VNHPH", "VNDAD"]
            pods = ["USLGB", "USNYC", "NLRTM", "DEHAM", "SGSIN", "JPTYO"]
            statuses = list(models.ShipmentStatus)
            container_types = ["20GP", "40GP", "40HC", "45HC"]

            db.commit()  # Commit users first to get IDs
            admin_db = db.query(models.User).filter(models.User.email == "admin@drxlogistic.vn").first()
            customer_list = db.query(models.Customer).all()
            carrier_list = db.query(models.Carrier).all()

            for i in range(1, 16):
                etd = date.today() + timedelta(days=random.randint(-30, 30))
                eta = etd + timedelta(days=random.randint(14, 35))
                booking = models.Booking(
                    booking_no=f"DRX2024{i:04d}",
                    customer_id=random.choice(customer_list).id,
                    carrier_id=random.choice(carrier_list).id,
                    pol=random.choice(pols),
                    pod=random.choice(pods),
                    etd=etd, eta=eta,
                    container_type=random.choice(container_types),
                    container_count=random.randint(1, 5),
                    commodity=random.choice(["Electronics", "Garments", "Furniture", "Food Products", "Machinery"]),
                    status=random.choice(statuses),
                    created_by=admin_db.id if admin_db else 1
                )
                db.add(booking)

            db.commit()

            # Sample invoices
            invoice_list_customer = db.query(models.Customer).all()
            booking_list = db.query(models.Booking).all()
            for i in range(1, 10):
                amount = round(random.uniform(5000000, 50000000), 0)
                vat = round(amount * 0.1, 0)
                customer = random.choice(invoice_list_customer)
                booking = random.choice(booking_list)
                inv = models.Invoice(
                    invoice_no=f"INV2024{i:04d}",
                    customer_id=customer.id,
                    booking_id=booking.id,
                    amount=amount, vat=vat,
                    total=amount + vat,
                    currency="VND",
                    issue_date=date.today() - timedelta(days=random.randint(0, 60)),
                    due_date=date.today() + timedelta(days=random.randint(-10, 30)),
                    status=random.choice(["unpaid", "paid", "paid", "overdue"])
                )
                db.add(inv)

            db.commit()
    finally:
        db.close()
