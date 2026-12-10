from app import db
from app.models import User

class UserRepository:
    @staticmethod
    def get_by_username(username: str):
        return User.query.filter_by(username=username).first()

    @staticmethod
    def get_by_id(user_id: int):
        return db.session.get(User, user_id)

    @staticmethod
    def create(username: str, email: str, password: str, role: str) -> User:
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def exists(username: str, email: str) -> bool:
        return User.query.filter((User.username == username) | (User.email == email)).first() is not None

    @staticmethod
    def get_all():
        return User.query.all()