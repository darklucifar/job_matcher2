# create_db.py
from app import create_app, db

app = create_app()
with app.app_context():
    db.create_all()
    print("資料庫建立完成")
