import os
import sys
from app import create_app, db
from app.models import User

# Указываем путь к папке dist, где лежит exe и база
os.chdir("dist")

app = create_app()
with app.app_context():
    # Проверяем, есть ли уже админ
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", email="admin@crm.local", role="admin")
        admin.set_password("admin111")
        db.session.add(admin)
        db.session.commit()
        print("Админ успешно добавлен в базу dist/crm.db")
    else:
        print("Админ уже существует в базе.")