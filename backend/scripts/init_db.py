import os
import sys

# Thêm thư mục backend vào path để import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import engine, Base
from app import models

def init_db():
    print("Khởi tạo SQLite database (drx_logistic.db)...")
    Base.metadata.create_all(bind=engine)
    print("Sẵn sàng!")

if __name__ == "__main__":
    init_db()
