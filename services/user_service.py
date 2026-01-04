import datetime
from sqlalchemy.orm import Session
from models.user import User
from models.schemas import UserCreate, UserRole
from core.security import get_password_hash, verify_password

# Basic CRUD
def create_user(db: Session, user: UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        phone=user.phone,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

# E-commerce specific
def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user

def update_user_stats(db: Session, user_id: int, order_amount: float):
    """Update user stats after order"""
    user = get_user_by_id(db, user_id)
    if user:
        user.total_orders += 1
        user.total_spent += order_amount
        user.loyalty_points += int(order_amount)  # 1 point per $1
        user.last_order_date = datetime.utcnow()
        db.commit()
    return user

def get_sellers(db: Session, skip: int = 0, limit: int = 100):
    return db.query(User).filter(User.role == UserRole.SELLER).offset(skip).limit(limit).all()

def update_address(db: Session, user_id: int, address_data: dict):
    user = get_user_by_id(db, user_id)
    if user:
        for field, value in address_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        db.commit()
        db.refresh(user)
    return user

def change_user_role(db: Session, user_id: int, role: UserRole):
    """Change user role (e.g., promote to seller)"""
    user = get_user_by_id(db, user_id)
    if user:
        user.role = role
        db.commit()
        db.refresh(user)
    return user
