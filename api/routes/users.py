from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from models.schemas import UserResponse, AddressUpdate
from services.user_service import (
    get_user_by_id, update_address, get_sellers, update_user_stats
)
from api.dependencies import get_current_user, require_roles
from models.schemas import UserRole

router = APIRouter()

@router.get("/sellers", response_model=list[UserResponse])
async def list_sellers(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List all sellers for customer browsing"""
    return get_sellers(db, skip=skip, limit=limit)

@router.put("/address", response_model=UserResponse)
async def update_user_address(
    address_data: AddressUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update shipping/billing address"""
    return update_address(db, current_user.id, address_data.dict(exclude_unset=True))

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(require_roles([UserRole.ADMIN]))
):
    """Get user profile (admin only)"""
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/{user_id}/order-complete")
async def record_order_completion(
    user_id: int,
    order_amount: float,
    db: Session = Depends(get_db),
    current_user = Depends(require_roles([UserRole.ADMIN]))  # Called by order service
):
    """Record order completion and update user stats"""
    user = update_user_stats(db, user_id, order_amount)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User stats updated", "loyalty_points": user.loyalty_points}
