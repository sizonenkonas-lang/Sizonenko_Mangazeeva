from app import create_app
from app.seeders import seed_all

app = create_app()
with app.app_context():
    seed_all()