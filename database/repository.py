"""
Repository pattern implementation for database operations
"""
from typing import Type, TypeVar, Generic, List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc
from datetime import datetime

from database.session import Base
from models.user import User, UserRole

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    """
    Base repository with common CRUD operations
    """

    def __init__(self, model: Type[ModelType], db: Session):
        """
        Initialize repository

        Args:
            model: SQLAlchemy model class
            db: Database session
        """
        self.model = model
        self.db = db

    def get(self, id: int) -> Optional[ModelType]:
        """
        Get record by ID

        Args:
            id: Record ID

        Returns:
            Model instance or None
        """
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_by(self, **filters) -> Optional[ModelType]:
        """
        Get single record by filters

        Args:
            **filters: Filter conditions

        Returns:
            Model instance or None
        """
        query = self.db.query(self.model)
        for field, value in filters.items():
            query = query.filter(getattr(self.model, field) == value)
        return query.first()

    def get_multi(
        self,
        skip: int = 0,
        limit: int = 100,
        order_by: Optional[str] = None,
        desc_order: bool = False
    ) -> List[ModelType]:
        """
        Get multiple records with pagination

        Args:
            skip: Number of records to skip
            limit: Maximum number of records
            order_by: Field to order by
            desc_order: Order descending

        Returns:
            List of model instances
        """
        query = self.db.query(self.model)

        if order_by:
            field = getattr(self.model, order_by)
            if desc_order:
                query = query.order_by(desc(field))
            else:
                query = query.order_by(asc(field))

        return query.offset(skip).limit(limit).all()

    def get_all(self) -> List[ModelType]:
        """
        Get all records

        Returns:
            List of all model instances
        """
        return self.db.query(self.model).all()

    def create(self, obj_in: Dict[str, Any]) -> ModelType:
        """
        Create new record

        Args:
            obj_in: Dictionary with model data

        Returns:
            Created model instance
        """
        db_obj = self.model(**obj_in)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def update(self, db_obj: ModelType, obj_in: Dict[str, Any]) -> ModelType:
        """
        Update existing record

        Args:
            db_obj: Existing model instance
            obj_in: Dictionary with update data

        Returns:
            Updated model instance
        """
        for field, value in obj_in.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)

        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, id: int) -> bool:
        """
        Delete record by ID

        Args:
            id: Record ID

        Returns:
            True if deleted, False if not found
        """
        db_obj = self.get(id)
        if db_obj:
            self.db.delete(db_obj)
            self.db.commit()
            return True
        return False

    def count(self) -> int:
        """
        Count total records

        Returns:
            Total count
        """
        return self.db.query(self.model).count()

    def exists(self, id: int) -> bool:
        """
        Check if record exists

        Args:
            id: Record ID

        Returns:
            True if exists
        """
        return self.get(id) is not None

    def filter_by(self, **filters) -> List[ModelType]:
        """
        Filter records by conditions

        Args:
            **filters: Filter conditions

        Returns:
            List of filtered model instances
        """
        query = self.db.query(self.model)
        for field, value in filters.items():
            query = query.filter(getattr(self.model, field) == value)
        return query.all()

    def search(self, field: str, search_term: str) -> List[ModelType]:
        """
        Search records by field containing term

        Args:
            field: Field to search in
            search_term: Term to search for

        Returns:
            List of matching model instances
        """
        query = self.db.query(self.model)
        field_attr = getattr(self.model, field)
        return query.filter(field_attr.contains(search_term)).all()

class UserRepository(BaseRepository[User]):
    """
    User-specific repository with additional methods
    """

    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username

        Args:
            username: Username

        Returns:
            User or None
        """
        return self.get_by(username=username)

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email

        Args:
            email: Email address

        Returns:
            User or None
        """
        return self.get_by(email=email)

    def create_user(self, user_data: Dict[str, Any]) -> User:
        """
        Create new user with hashed password

        Args:
            user_data: User data including password

        Returns:
            Created user
        """
        from utils.auth import get_password_hash

        # Hash password if present
        if 'password' in user_data:
            user_data['hashed_password'] = get_password_hash(user_data.pop('password'))

        return self.create(user_data)

    def update_user(self, user_id: int, user_data: Dict[str, Any]) -> Optional[User]:
        """
        Update user with password handling

        Args:
            user_id: User ID
            user_data: Update data

        Returns:
            Updated user or None
        """
        from utils.auth import get_password_hash

        user = self.get(user_id)
        if not user:
            return None

        # Hash password if updating
        if 'password' in user_data:
            user_data['hashed_password'] = get_password_hash(user_data.pop('password'))

        return self.update(user, user_data)

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user

        Args:
            username: Username
            password: Plain text password

        Returns:
            User if authenticated, None otherwise
        """
        from utils.auth import verify_password

        user = self.get_by_username(username)
        if not user:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        if not user.is_active:
            return None

        return user

    def update_last_login(self, user_id: int) -> Optional[User]:
        """
        Update user's last login timestamp

        Args:
            user_id: User ID

        Returns:
            Updated user or None
        """
        user = self.get(user_id)
        if user:
            user.last_login = datetime.utcnow()
            self.db.commit()
            self.db.refresh(user)
        return user

    def change_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        """
        Change user password

        Args:
            user_id: User ID
            current_password: Current plain text password
            new_password: New plain text password

        Returns:
            True if successful, False otherwise
        """
        from utils.auth import verify_password, get_password_hash

        user = self.get(user_id)
        if not user:
            return False

        if not verify_password(current_password, user.hashed_password):
            return False

        user.hashed_password = get_password_hash(new_password)
        self.db.commit()
        return True

    def get_active_users(self) -> List[User]:
        """
        Get all active users

        Returns:
            List of active users
        """
        return self.filter_by(is_active=True)

    def get_users_by_role(self, role: UserRole) -> List[User]:
        """
        Get users by role

        Args:
            role: User role

        Returns:
            List of users with specified role
        """
        return self.filter_by(role=role)

    def deactivate_user(self, user_id: int) -> bool:
        """
        Deactivate user (soft delete)

        Args:
            user_id: User ID

        Returns:
            True if successful
        """
        user = self.get(user_id)
        if user:
            user.is_active = False
            self.db.commit()
            return True
        return False

    def activate_user(self, user_id: int) -> bool:
        """
        Activate user

        Args:
            user_id: User ID

        Returns:
            True if successful
        """
        user = self.get(user_id)
        if user:
            user.is_active = True
            self.db.commit()
            return True
        return False

    def verify_user(self, user_id: int) -> bool:
        """
        Mark user as verified

        Args:
            user_id: User ID

        Returns:
            True if successful
        """
        user = self.get(user_id)
        if user:
            user.is_verified = True
            self.db.commit()
            return True
        return False

    def update_user_role(self, user_id: int, role: UserRole) -> bool:
        """
        Update user role

        Args:
            user_id: User ID
            role: New role

        Returns:
            True if successful
        """
        user = self.get(user_id)
        if user:
            user.role = role
            self.db.commit()
            return True
        return False

    def search_users(self, search_term: str) -> List[User]:
        """
        Search users by username, email, or full name

        Args:
            search_term: Search term

        Returns:
            List of matching users
        """
        query = self.db.query(self.model)
        return query.filter(
            (User.username.contains(search_term)) |
            (User.email.contains(search_term)) |
            (User.full_name.contains(search_term))
        ).all()

# Repository factory functions
def get_user_repository(db: Session) -> UserRepository:
    """
    Get user repository instance

    Args:
        db: Database session

    Returns:
        UserRepository instance
    """
    return UserRepository(db)

def get_repository(model_class: Type[ModelType], db: Session) -> BaseRepository[ModelType]:
    """
    Get repository for any model

    Args:
        model_class: Model class
        db: Database session

    Returns:
        BaseRepository instance
    """
    return BaseRepository(model_class, db)
