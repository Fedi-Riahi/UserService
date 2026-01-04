from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database.session import get_db
from models.schemas import Token, UserCreate, UserResponse, LoginRequest, SellerRegister
from services.user_service import create_user, authenticate_user, change_user_role
from core.security import create_access_token
from api.dependencies import get_current_user
from models.schemas import UserRole

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """Register a new customer"""
    # Check if user exists
    from services.user_service import get_user_by_username, get_user_by_email

    if get_user_by_username(db, user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )

    if get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create user (default role is CUSTOMER)
    return create_user(db, user_data)

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login and get token"""
    user = authenticate_user(db, form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is inactive"
        )

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/become-seller", response_model=UserResponse)
async def become_seller(
    seller_data: SellerRegister,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Customer becomes a seller"""
    if current_user.role != UserRole.CUSTOMER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already a seller or admin"
        )

    # Update to seller role with store name
    updated_user = change_user_role(db, current_user.id, UserRole.SELLER)
    updated_user.store_name = seller_data.store_name
    db.commit()
    db.refresh(updated_user)

    return updated_user

@router.get("/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    """Get current user info"""
    return current_user

@router.post("/change-password")
async def change_password_endpoint(
    password_data: dict,  # {current_password: str, new_password: str}
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change password"""
    from services.user_service import change_password as change_pwd

    success = change_pwd(
        db,
        current_user.id,
        password_data["current_password"],
        password_data["new_password"]
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    return {"message": "Password changed successfully"}
