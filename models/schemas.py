from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime
from typing import Optional
from enum import Enum

# Enums for e-commerce
class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    SELLER = "SELLER"
    ADMIN = "ADMIN"

# User schemas
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    phone: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)
    role: UserRole = UserRole.CUSTOMER  # Default to customer

    @validator('password')
    def validate_password_length(cls, v):
        # bcrypt has a 72-byte limit
        if len(v.encode('utf-8')) > 72:
            raise ValueError('Password cannot be longer than 72 characters')
        return v

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None

class UserInDB(UserBase):
    id: int
    role: UserRole
    is_active: bool
    is_email_verified: bool
    is_phone_verified: bool
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    total_orders: int = 0
    total_spent: float = 0.0
    loyalty_points: int = 0
    store_name: Optional[str] = None  # For sellers
    seller_rating: Optional[float] = None  # For sellers
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class UserResponse(UserInDB):
    pass

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginRequest(BaseModel):
    username: str
    password: str

# Seller registration
class SellerRegister(BaseModel):
    store_name: str = Field(..., min_length=2, max_length=100)

# Address update
class AddressUpdate(BaseModel):
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None

# Password change
class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)

# Order completion (for order service to update user stats)
class OrderCompletion(BaseModel):
    user_id: int
    order_amount: float
